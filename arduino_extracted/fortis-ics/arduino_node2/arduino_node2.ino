#include <SoftwareSerial.h>
#include <DHT.h>
#include <Crypto.h>
#include <SHA256.h>
#include <Hash.h>
#include <AES.h>

// ========================================================
// PINS
// ========================================================

#define DHT_PIN 4
#define DHT_TYPE DHT11

SoftwareSerial SecuritySerial(2, 3); // RX, TX
DHT dht(DHT_PIN, DHT_TYPE);

// ========================================================
// SECURITY KEYS
// ========================================================

const char KEY[] = "UNO_SECRET_KEY_2026";
const char AES_MASTER_KEY[] = "FORTIS_ICS_AES_MASTER_2026";

// ========================================================
// SEQUENCE
// ========================================================

uint32_t sequence = 1;

// ========================================================
// ADAPTIVE SECURITY LEVEL
// ========================================================

const char *threatLevel = "LOW";

// ========================================================
// CRYPTO POLICY
// ========================================================

enum CryptoPolicy
{
    POLICY_LIGHTWEIGHT,
    POLICY_NORMAL,
    POLICY_ENHANCED,
    POLICY_PARANOID
};

CryptoPolicy currentPolicy = POLICY_LIGHTWEIGHT;

uint32_t keyVersion = 1;
uint32_t packetsSinceRotation = 0;

// ========================================================
// PARSE BLUE PILL POLICY
// ========================================================

CryptoPolicy parsePolicy(const String &response)
{
    if (response.indexOf(",LIGHTWEIGHT") != -1)
        return POLICY_LIGHTWEIGHT;

    if (response.indexOf(",NORMAL") != -1)
        return POLICY_NORMAL;

    if (response.indexOf(",ENHANCED") != -1)
        return POLICY_ENHANCED;

    if (response.indexOf(",PARANOID") != -1)
        return POLICY_PARANOID;

    return POLICY_PARANOID;
}

// ========================================================
// POLICY STRING
// ========================================================

const char *policyToString(CryptoPolicy policy)
{
    switch (policy)
    {
        case POLICY_LIGHTWEIGHT:
            return "LIGHTWEIGHT";

        case POLICY_NORMAL:
            return "NORMAL";

        case POLICY_ENHANCED:
            return "ENHANCED";

        case POLICY_PARANOID:
            return "PARANOID";

        default:
            return "UNKNOWN";
    }
}

// ========================================================
// POLICY -> ALGORITHM
// ========================================================

const char *policyToAlgorithm(CryptoPolicy policy)
{
    switch (policy)
    {
        case POLICY_LIGHTWEIGHT:
        case POLICY_NORMAL:
            return "AES-128";

        case POLICY_ENHANCED:
        case POLICY_PARANOID:
            return "AES-256";

        default:
            return "AES-256";
    }
}

// ========================================================
// KEY ROTATION INTERVAL
// ========================================================

uint32_t getRotationInterval(CryptoPolicy policy)
{
    switch (policy)
    {
        case POLICY_LIGHTWEIGHT:
            return 0;

        case POLICY_NORMAL:
            return 10;

        case POLICY_ENHANCED:
            return 5;

        case POLICY_PARANOID:
            return 1;

        default:
            return 1;
    }
}

// ========================================================
// UPDATE KEY ROTATION
// ========================================================

void updateKeyRotation(CryptoPolicy policy)
{
    bool policyChanged = (policy != currentPolicy);

    if (policyChanged)
    {
        currentPolicy = policy;
        keyVersion++;
        packetsSinceRotation = 0;

        Serial.println(
            F("[KEY] POLICY CHANGE -> KEY ROTATED")
        );

        return;
    }

    uint32_t interval =
        getRotationInterval(policy);

    if (interval == 0)
        return;

    if (packetsSinceRotation >= interval)
    {
        keyVersion++;
        packetsSinceRotation = 0;

        Serial.println(
            F("[KEY] ROTATION EVENT")
        );
    }
}

// ========================================================
// DERIVE AES KEY
// Deterministic Epoch-Based Key Derivation (NIST SP 800-57 / SP 800-131A)
// ========================================================

void deriveAESKey(
    CryptoPolicy policy,
    uint32_t version,
    uint8_t *key,
    size_t keyLength
)
{
    char material[96];

    snprintf(
        material,
        sizeof(material),
        "%s|%s|V=%lu",
        AES_MASTER_KEY,
        policyToString(policy),
        (unsigned long)version
    );

    SHA256 sha256;

    sha256.reset();

    sha256.update(
        (const uint8_t *)material,
        strlen(material)
    );

    uint8_t hash[32];

    sha256.finalize(
        hash,
        sizeof(hash)
    );

    memcpy(
        key,
        hash,
        keyLength
    );

    Serial.print(F("[KDF] MATERIAL: "));
    Serial.println(material);

    Serial.print(F("[KDF] KEY: "));

    for (size_t i = 0; i < keyLength; i++)
    {
        if (key[i] < 0x10)
            Serial.print("0");

        Serial.print(key[i], HEX);
    }

    Serial.println();
}

// ========================================================
// PRINT HEX BYTE TO BOTH SERIAL PORTS
// ========================================================

void printHexBoth(uint8_t value)
{
    if (value < 16)
    {
        Serial.print('0');
        SecuritySerial.print('0');
    }

    Serial.print(value, HEX);
    SecuritySerial.print(value, HEX);
}

// ========================================================
// SEND ENCRYPTED PACKET
// ========================================================

bool encryptAndSendPacket(
    const char *plaintext,
    const char *hmac,
    uint32_t seq,
    CryptoPolicy policy
)
{
    updateKeyRotation(policy);

    bool useAES256 =
        (policy == POLICY_ENHANCED ||
         policy == POLICY_PARANOID);

    size_t keyLength =
        useAES256 ? 32 : 16;

    uint8_t key[32];
    uint8_t block[16];
    uint8_t previous[16];
    uint8_t iv[16];

    deriveAESKey(
        policy,
        keyVersion,
        key,
        keyLength
    );

    size_t inputLen =
        strlen(plaintext);

    size_t padding =
        16 - (inputLen % 16);

    size_t paddedLen =
        inputLen + padding;

    for (int i = 0; i < 16; i++)
    {
        iv[i] =
            (uint8_t)random(0, 256);
    }

    memcpy(
        previous,
        iv,
        16
    );

    Serial.println();
    Serial.println(
        F("========== ENCRYPTED PACKET ==========")
    );

    Serial.print(F("ENC|1.0|UNO_01|SEQ="));
    Serial.print(seq);

    SecuritySerial.print(F("ENC|1.0|UNO_01|SEQ="));
    SecuritySerial.print(seq);

    Serial.print(F("|POLICY="));
    Serial.print(policyToString(policy));

    SecuritySerial.print(F("|POLICY="));
    SecuritySerial.print(policyToString(policy));

    Serial.print(F("|ALG="));
    SecuritySerial.print(F("|ALG="));

    if (useAES256)
    {
        Serial.print(F("AES256"));
        SecuritySerial.print(F("AES256"));
    }
    else
    {
        Serial.print(F("AES128"));
        SecuritySerial.print(F("AES128"));
    }

    Serial.print(F("|KEYVER="));
    Serial.print(keyVersion);

    SecuritySerial.print(F("|KEYVER="));
    SecuritySerial.print(keyVersion);

    Serial.print(F("|IV="));
    SecuritySerial.print(F("|IV="));

    for (int i = 0; i < 16; i++)
    {
        printHexBoth(iv[i]);
    }

    Serial.print(F("|DATA="));
    SecuritySerial.print(F("|DATA="));

    static char cipherHex[256];
    size_t hexPos = 0;

    // ======================================================
    // AES-128
    // ======================================================

    if (!useAES256)
    {
        AES128 aes;

        if (!aes.setKey(key, 16))
            return false;

        for (
            size_t offset = 0;
            offset < paddedLen;
            offset += 16
        )
        {
            for (int i = 0; i < 16; i++)
            {
                size_t index =
                    offset + i;

                uint8_t value;

                if (index < inputLen)
                {
                    value =
                        (uint8_t)plaintext[index];
                }
                else
                {
                    value =
                        (uint8_t)padding;
                }

                block[i] =
                    value ^ previous[i];
            }

            aes.encryptBlock(
                block,
                block
            );

            for (int i = 0; i < 16; i++)
            {
                sprintf(&cipherHex[hexPos], "%02X", block[i]);
                hexPos += 2;
            }

            memcpy(
                previous,
                block,
                16
            );
        }
    }

    // ======================================================
    // AES-256
    // ======================================================

    else
    {
        AES256 aes;

        if (!aes.setKey(key, 32))
            return false;

        for (
            size_t offset = 0;
            offset < paddedLen;
            offset += 16
        )
        {
            for (int i = 0; i < 16; i++)
            {
                size_t index =
                    offset + i;

                uint8_t value;

                if (index < inputLen)
                {
                    value =
                        (uint8_t)plaintext[index];
                }
                else
                {
                    value =
                        (uint8_t)padding;
                }

                block[i] =
                    value ^ previous[i];
            }

            aes.encryptBlock(
                block,
                block
            );

            for (int i = 0; i < 16; i++)
            {
                sprintf(&cipherHex[hexPos], "%02X", block[i]);
                hexPos += 2;
            }

            memcpy(
                previous,
                block,
                16
            );
        }
    }

    cipherHex[hexPos] = '\0';

    Serial.print(cipherHex);
    SecuritySerial.print(cipherHex);

    // ======================================================
    // HMAC (ENCRYPT-THEN-MAC)
    // Compute HMAC over the ciphertext hex string
    // ======================================================

    char cipherHmac[65];
    makeHMAC(cipherHex, cipherHmac);

    Serial.print(F("|HMAC="));
    Serial.println(cipherHmac);

    SecuritySerial.print(F("|HMAC="));
    SecuritySerial.println(cipherHmac);

    Serial.println(
        F("AES ENCRYPTION SUCCESS")
    );

    Serial.println(
        F("ENCRYPTED PACKET SENT TO BLUE PILL")
    );

    Serial.println(
        F("======================================")
    );

    packetsSinceRotation++;

    return true;
}

// ========================================================
// HMAC-SHA256
// ========================================================

void makeHMAC(
    const char *message,
    char *out
)
{
    uint8_t mac[32];

    hmac<SHA256>(
        mac,
        sizeof(mac),
        KEY,
        strlen(KEY),
        message,
        strlen(message)
    );

    for (int i = 0; i < 32; i++)
    {
        sprintf(
            &out[i * 2],
            "%02X",
            mac[i]
        );
    }

    out[64] = '\0';
}

// ========================================================
// SEND TELEMETRY PACKET
// ========================================================

void sendPacket(uint32_t seq)
{
    float temperature =
        dht.readTemperature();

    float humidity =
        dht.readHumidity();

    if (
        isnan(temperature) ||
        isnan(humidity)
    )
    {
        Serial.println(
            F("DHT ERROR")
        );

        return;
    }

    int temp10 =
        (int)(temperature * 10);

    int hum10 =
        (int)(humidity * 10);

    char packet[128];
    char hmac[65];

    // Evaluation Test Harness Parameter:
    // THREAT_TEST is used exclusively as a controlled benchmark hook to inject simulated
    // threat levels and evaluate gatekeeper state transitions under reproducible experimental conditions.
    snprintf(
        packet,
        sizeof(packet),
        "PKT,1.0,UNO_01,SEQ=%lu,TEMP=%d.%d,HUM=%d.%d,THREAT_TEST=%s",
        (unsigned long)seq,
        temp10 / 10,
        abs(temp10 % 10),
        hum10 / 10,
        abs(hum10 % 10),
        threatLevel
    );

    makeHMAC(
        packet,
        hmac
    );

    SecuritySerial.print(packet);

    SecuritySerial.print(
        F(",HMAC=")
    );

    SecuritySerial.println(hmac);

    Serial.print(
        F("Sent: ")
    );

    Serial.print(packet);

    Serial.print(
        F(",HMAC=")
    );

    Serial.println(hmac);

    unsigned long start =
        millis();

    while (
        millis() - start < 500
    )
    {
        if (SecuritySerial.available())
        {
            String response =
                SecuritySerial.readStringUntil('\n');

            response.trim();

            Serial.print(
                F("Blue Pill: ")
            );

            Serial.println(response);

            if (
                response.indexOf(",VALID,") >= 0
            )
            {
                Serial.println(
                    F("DEBUG: AUTH VALID")
                );

                Serial.println(
                    F("DEBUG: STARTING AES")
                );

                CryptoPolicy policy =
                    parsePolicy(response);

                if (
                    encryptAndSendPacket(
                        packet,
                        hmac,
                        seq,
                        policy
                    )
                )
                {
                    Serial.println(
                        F("DEBUG: ENCRYPTED PACKET READY")
                    );
                }
                else
                {
                    Serial.println(
                        F("AES ENCRYPTION FAILED")
                    );
                }
            }
            else
            {
                Serial.println(
                    F("AES ENCRYPTION NOT AUTHORIZED")
                );
            }

            break;
        }
    }
}

// ========================================================
// PROCESS COMMAND
// ========================================================

void processCommand()
{
  static char commandBuffer[40];
  static uint8_t commandIndex = 0;

  while (Serial.available() > 0)
  {
    char c = Serial.read();

    // End of command
    if (c == '\n' || c == '\r')
    {
      if (commandIndex == 0)
        continue;

      commandBuffer[commandIndex] = '\0';

      String command = String(commandBuffer);
      command.trim();

      commandIndex = 0;
      memset(commandBuffer, 0, sizeof(commandBuffer));

      // ======================================================
      // LOW
      // ======================================================

      if (command.equalsIgnoreCase("ATTACK,LOW"))
      {
        threatLevel = "LOW";

        Serial.println();
        Serial.println(F(">>> UNO SECURITY LEVEL: LOW <<<"));
        Serial.println(F("Policy expected: LIGHTWEIGHT"));
        Serial.println();
      }

      // ======================================================
      // MEDIUM
      // ======================================================

      else if (command.equalsIgnoreCase("ATTACK,MEDIUM"))
      {
        threatLevel = "MEDIUM";

        Serial.println();
        Serial.println(F(">>> UNO SECURITY LEVEL: MEDIUM <<<"));
        Serial.println(F("Policy expected: NORMAL"));
        Serial.println();
      }

      // ======================================================
      // HIGH
      // ======================================================

      else if (command.equalsIgnoreCase("ATTACK,HIGH"))
      {
        threatLevel = "HIGH";

        Serial.println();
        Serial.println(F(">>> UNO SECURITY LEVEL: HIGH <<<"));
        Serial.println(F("Policy expected: ENHANCED"));
        Serial.println();
      }

      // ======================================================
      // CRITICAL
      // ======================================================

      else if (command.equalsIgnoreCase("ATTACK,CRITICAL"))
      {
        threatLevel = "CRITICAL";

        Serial.println();
        Serial.println(F(">>> UNO SECURITY LEVEL: CRITICAL <<<"));
        Serial.println(F("Policy expected: PARANOID"));
        Serial.println();
      }

      // ======================================================
      // NORMAL
      // ======================================================

      else if (command.equalsIgnoreCase("NORMAL"))
      {
        threatLevel = "LOW";

        Serial.println();
        Serial.println(F(">>> UNO NORMAL MODE <<<"));
        Serial.println(F("Policy expected: LIGHTWEIGHT"));
        Serial.println();
      }

      // ======================================================
      // STATUS
      // ======================================================

      else if (command.equalsIgnoreCase("STATUS"))
      {
        Serial.println();
        Serial.println(F("=========== UNO STATUS ==========="));

        Serial.print(F("Sequence      : "));
        Serial.println(sequence);

        Serial.print(F("Threat Level  : "));
        Serial.println(threatLevel);

        Serial.println(F("Expected Policy:"));

        if (strcmp(threatLevel, "LOW") == 0)
        {
          Serial.println(F("LIGHTWEIGHT"));
        }
        else if (strcmp(threatLevel, "MEDIUM") == 0)
        {
          Serial.println(F("NORMAL"));
        }
        else if (strcmp(threatLevel, "HIGH") == 0)
        {
          Serial.println(F("ENHANCED"));
        }
        else
        {
          Serial.println(F("PARANOID"));
        }

        Serial.println(F("=================================="));
        Serial.println();
      }

      // ======================================================
      // UNKNOWN COMMAND
      // ======================================================

      else
      {
        Serial.print(F("[UNO] Unknown command: "));
        Serial.println(command);
        Serial.println(F("Use: STATUS / NORMAL / ATTACK,LOW / ATTACK,MEDIUM / ATTACK,HIGH / ATTACK,CRITICAL"));
      }
    }
    else
    {
      // Store character if buffer has room
      if (commandIndex < sizeof(commandBuffer) - 1)
      {
        commandBuffer[commandIndex++] = c;
      }
      else
      {
        commandIndex = 0;

        Serial.println(F("[UNO] Command too long"));
      }
    }
  }
}

// ========================================================
// SETUP
// ========================================================

void setup()
{
    Serial.begin(115200);

    SecuritySerial.begin(9600);

    dht.begin();

    // Prototype IV entropy source.
    // Not a cryptographic RNG.
    randomSeed(
        analogRead(A0)
    );

    Serial.println();

    Serial.println(
        F("=================================")
    );

    Serial.println(
        F("       UNO ADAPTIVE NODE")
    );

    Serial.println(
        F("=================================")
    );

    Serial.println(
        F("DHT11 READY")
    );

    Serial.println(
        F("HMAC-SHA256 READY")
    );

    Serial.println(
        F("BLUE PILL SECURITY LINK READY")
    );

    Serial.println();

    Serial.println(
        F("Commands:")
    );

    Serial.println(
        F("  ATTACK,LOW")
    );

    Serial.println(
        F("  ATTACK,MEDIUM")
    );

    Serial.println(
        F("  ATTACK,HIGH")
    );

    Serial.println(
        F("  ATTACK,CRITICAL")
    );

    Serial.println(
        F("  NORMAL")
    );

    Serial.println(
        F("  STATUS")
    );

    Serial.println();
}

// ========================================================
// LOOP
// ========================================================

void loop()
{
  processCommand();

  static unsigned long lastPacketTime = 0;

  if (millis() - lastPacketTime >= 1500)
  {
    lastPacketTime = millis();

    sendPacket(sequence);
    sequence++;
  }
}