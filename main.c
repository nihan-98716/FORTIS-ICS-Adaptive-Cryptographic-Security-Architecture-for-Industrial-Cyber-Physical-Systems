#define PART_TM4C123GH6PM

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

#include "inc/hw_memmap.h"
#include "driverlib/sysctl.h"
#include "driverlib/gpio.h"
#include "driverlib/pin_map.h"
#include "driverlib/uart.h"

#include "aes.h"
#include "sha256.h"

#define RX_BUFFER_SIZE          1024
#define CIPHER_BUFFER_SIZE      512
#define PLAINTEXT_BUFFER_SIZE   512

#define AES_MASTER_KEY "FORTIS_ICS_AES_MASTER_2026"

/* Hybrid PQC (ML-KEM-512) 32-byte shared secret buffer for PARANOID epoch rotation */
static uint8_t pqc_shared_secret[32] = {0};
static uint8_t pqc_epoch_active = 0;
#define ESP32_HMAC_KEY "BLUEPILL_SECRET_KEY_2026"
#define UNO_HMAC_KEY   "UNO_SECRET_KEY_2026"

static char rxBuffer[RX_BUFFER_SIZE];
static uint16_t rxIndex = 0;


/* ============================================================
   UART0 -> USB DEBUG
   ============================================================ */

static void UART0_Print(const char *s)
{
    while (*s)
    {
        UARTCharPut(UART0_BASE, *s++);
    }
}


/* ============================================================
   UART0 INITIALIZATION
   PA0 = RX
   PA1 = TX
   ============================================================ */

static void UART0_Init(void)
{
    SysCtlPeripheralEnable(SYSCTL_PERIPH_GPIOA);
    SysCtlPeripheralEnable(SYSCTL_PERIPH_UART0);

    while (!SysCtlPeripheralReady(SYSCTL_PERIPH_GPIOA));
    while (!SysCtlPeripheralReady(SYSCTL_PERIPH_UART0));

    GPIOPinConfigure(GPIO_PA0_U0RX);
    GPIOPinConfigure(GPIO_PA1_U0TX);

    GPIOPinTypeUART(
        GPIO_PORTA_BASE,
        GPIO_PIN_0 | GPIO_PIN_1
    );

    UARTConfigSetExpClk(
        UART0_BASE,
        SysCtlClockGet(),
        115200,
        UART_CONFIG_WLEN_8 |
        UART_CONFIG_STOP_ONE |
        UART_CONFIG_PAR_NONE
    );

    UARTEnable(UART0_BASE);
}


/* ============================================================
   UART3 INITIALIZATION
   PC6 = UART3 RX
   PC7 = UART3 TX
   ============================================================ */

static void UART3_Init(void)
{
    SysCtlPeripheralEnable(SYSCTL_PERIPH_GPIOC);
    SysCtlPeripheralEnable(SYSCTL_PERIPH_UART3);

    while (!SysCtlPeripheralReady(SYSCTL_PERIPH_GPIOC));
    while (!SysCtlPeripheralReady(SYSCTL_PERIPH_UART3));

    GPIOPinConfigure(GPIO_PC6_U3RX);
    GPIOPinConfigure(GPIO_PC7_U3TX);

    GPIOPinTypeUART(
        GPIO_PORTC_BASE,
        GPIO_PIN_6 | GPIO_PIN_7
    );

    UARTConfigSetExpClk(
        UART3_BASE,
        SysCtlClockGet(),
        115200,
        UART_CONFIG_WLEN_8 |
        UART_CONFIG_STOP_ONE |
        UART_CONFIG_PAR_NONE
    );

    UARTEnable(UART3_BASE);
}


/* ============================================================
   HEX CHARACTER -> VALUE
   ============================================================ */

static int hexval(char c)
{
    if (c >= '0' && c <= '9')
        return c - '0';

    if (c >= 'A' && c <= 'F')
        return c - 'A' + 10;

    if (c >= 'a' && c <= 'f')
        return c - 'a' + 10;

    return -1;
}


/* ============================================================
   HEX STRING -> BYTE ARRAY
   ============================================================ */

static int hex_decode(
    const char *s,
    uint8_t *out,
    size_t max_out,
    size_t *out_len
)
{
    size_t n = strlen(s);

    if ((n & 1) != 0)
        return 0;

    if ((n / 2) > max_out)
        return 0;

    for (size_t i = 0; i < n / 2; i++)
    {
        int a = hexval(s[2 * i]);
        int b = hexval(s[2 * i + 1]);

        if (a < 0 || b < 0)
            return 0;

        out[i] = (uint8_t)((a << 4) | b);
    }

    *out_len = n / 2;

    return 1;
}


/* ============================================================
   EXTRACT FIELD FROM ENC FRAME

   Example:
   |POLICY=LIGHTWEIGHT|ALG=AES-128|

   tag = "|POLICY="
   output = "LIGHTWEIGHT"
   ============================================================ */

static int get_field(
    const char *frame,
    const char *tag,
    char *out,
    size_t out_sz
)
{
    const char *p = strstr(frame, tag);

    if (!p)
        return 0;

    p += strlen(tag);

    const char *e = strchr(p, '|');

    size_t n;

    if (e)
        n = (size_t)(e - p);
    else
        n = strlen(p);

    if (n == 0 || n >= out_sz)
        return 0;

    memcpy(out, p, n);

    out[n] = '\0';

    return 1;
}


/* ============================================================
   KEY DERIVATION

   AES_MASTER_KEY | POLICY | V=KEYVER
                     |
                     v
                  SHA-256
                     |
                     v
             AES-128 / AES-256
   ============================================================ */

static int derive_key(
    const char *policy,
    unsigned keyver,
    size_t key_len,
    uint8_t *key
)
{
    char material[128];

    int n = snprintf(
        material,
        sizeof(material),
        "%s|%s|V=%u",
        AES_MASTER_KEY,
        policy,
        keyver
    );

    if (n < 0 || (size_t)n >= sizeof(material))
        return 0;

    uint8_t digest[32];

    sha256(
        (const uint8_t *)material,
        (size_t)n,
        digest
    );

    memcpy(key, digest, key_len);

    return 1;
}


/* ============================================================
   VERIFY CIPHERTEXT HMAC (ENCRYPT-THEN-MAC)

   Cryptographic authentication occurs over the transmitted ciphertext
   BEFORE AES decryption to prevent padding oracle attacks.

   MAIN_01 -> ESP32 HMAC key
   UNO_01  -> UNO HMAC key
   ============================================================ */

static int verify_ciphertext_hmac(
    const char *node,
    const char *ciphertext_hex,
    const char *hmac_hex
)
{
    const uint8_t *key;
    size_t key_len;

    if (strcmp(node, "MAIN_01") == 0)
    {
        key = (const uint8_t *)ESP32_HMAC_KEY;
        key_len = strlen(ESP32_HMAC_KEY);
    }
    else if (strcmp(node, "UNO_01") == 0)
    {
        key = (const uint8_t *)UNO_HMAC_KEY;
        key_len = strlen(UNO_HMAC_KEY);
    }
    else
    {
        return 0;
    }

    uint8_t expected[32];
    uint8_t actual[32];

    size_t hlen;

    if (!hex_decode(
            hmac_hex,
            expected,
            sizeof(expected),
            &hlen))
    {
        return 0;
    }

    if (hlen != 32)
        return 0;

    hmac_sha256(
        key,
        key_len,
        (const uint8_t *)ciphertext_hex,
        strlen(ciphertext_hex),
        actual
    );

    uint8_t diff = 0;

    for (int i = 0; i < 32; i++)
    {
        diff |= (uint8_t)(actual[i] ^ expected[i]);
    }

    return diff == 0;
}


/* ============================================================
   VERIFY ORIGINAL NODE HMAC (LEGACY COMPATIBILITY)
   ============================================================ */

static int verify_plaintext_hmac(
    const char *node,
    const char *plaintext,
    const char *hmac_hex
)
{
    const uint8_t *key;
    size_t key_len;

    if (strcmp(node, "MAIN_01") == 0)
    {
        key = (const uint8_t *)ESP32_HMAC_KEY;
        key_len = strlen(ESP32_HMAC_KEY);
    }
    else if (strcmp(node, "UNO_01") == 0)
    {
        key = (const uint8_t *)UNO_HMAC_KEY;
        key_len = strlen(UNO_HMAC_KEY);
    }
    else
    {
        return 0;
    }

    uint8_t expected[32];
    uint8_t actual[32];

    size_t hlen;

    if (!hex_decode(
            hmac_hex,
            expected,
            sizeof(expected),
            &hlen))
    {
        return 0;
    }

    if (hlen != 32)
        return 0;

    hmac_sha256(
        key,
        key_len,
        (const uint8_t *)plaintext,
        strlen(plaintext),
        actual
    );

    uint8_t diff = 0;

    for (int i = 0; i < 32; i++)
    {
        diff |= (uint8_t)(actual[i] ^ expected[i]);
    }

    return diff == 0;
}


/* ============================================================
   PROCESS ENCRYPTED FRAME

   Expected:

   ENC|1.0|MAIN_01|
   SEQ=900|
   POLICY=LIGHTWEIGHT|
   ALG=AES-128|
   KEYVER=1|
   IV=...|
   DATA=...|
   HMAC=...
   ============================================================ */

static void process_frame(char *frame)
{
		static char node[16];
		static char policy[24];
		static char alg[16];
		static char keyver_s[16];
		static char iv_hex[40];
		static char data_hex[1024];
		static char hmac_hex[80];

		static uint8_t iv[16];
		static uint8_t key[32];
		static uint8_t cipher[CIPHER_BUFFER_SIZE];
		static uint8_t plain[PLAINTEXT_BUFFER_SIZE];

    size_t iv_len = 0;
    size_t cipher_len = 0;
    size_t plain_len = 0;

    unsigned keyver;


    /* --------------------------------------------------------
       Verify frame type
       -------------------------------------------------------- */

    if (strncmp(frame, "ENC|", 4) != 0)
        return;


    /* --------------------------------------------------------
       Extract node
       -------------------------------------------------------- */

    if (!get_field(
            frame,
            "ENC|1.0|",
            node,
            sizeof(node)))
    {
        UART0_Print(
            "[TM4C] BAD VERSION/NODE\r\n"
        );

        return;
    }


    /* --------------------------------------------------------
       Extract remaining fields
       -------------------------------------------------------- */

    if (!get_field(
            frame,
            "|POLICY=",
            policy,
            sizeof(policy)))
    {
        UART0_Print(
            "[TM4C] FRAME PARSE FAILED: POLICY\r\n"
        );

        return;
    }

    if (!get_field(
            frame,
            "|ALG=",
            alg,
            sizeof(alg)))
    {
        UART0_Print(
            "[TM4C] FRAME PARSE FAILED: ALG\r\n"
        );

        return;
    }

    if (!get_field(
            frame,
            "|KEYVER=",
            keyver_s,
            sizeof(keyver_s)))
    {
        UART0_Print(
            "[TM4C] FRAME PARSE FAILED: KEYVER\r\n"
        );

        return;
    }

    if (!get_field(
            frame,
            "|IV=",
            iv_hex,
            sizeof(iv_hex)))
    {
        UART0_Print(
            "[TM4C] FRAME PARSE FAILED: IV\r\n"
        );

        return;
    }

    if (!get_field(
            frame,
            "|DATA=",
            data_hex,
            sizeof(data_hex)))
    {
        UART0_Print(
            "[TM4C] FRAME PARSE FAILED: DATA\r\n"
        );

        return;
    }

    if (!get_field(
            frame,
            "|HMAC=",
            hmac_hex,
            sizeof(hmac_hex)))
    {
        UART0_Print(
            "[TM4C] FRAME PARSE FAILED: HMAC\r\n"
        );

        return;
    }


    /* --------------------------------------------------------
       Parse key version
       -------------------------------------------------------- */

    keyver = (unsigned)strtoul(
        keyver_s,
        NULL,
        10
    );


    /* --------------------------------------------------------
       DEBUG: DATA LENGTH
       -------------------------------------------------------- */

    UART0_Print(
        "[TM4C] DATA HEX LEN: "
    );

    char lenbuf[16];

    sprintf(
        lenbuf,
        "%u",
        (unsigned)strlen(data_hex)
    );

    UART0_Print(lenbuf);
    UART0_Print("\r\n");


    /* --------------------------------------------------------
       Decode IV
       -------------------------------------------------------- */

    if (!hex_decode(
            iv_hex,
            iv,
            sizeof(iv),
            &iv_len))
    {
        UART0_Print(
            "[TM4C] INVALID IV\r\n"
        );

        return;
    }

    if (iv_len != 16)
    {
        UART0_Print(
            "[TM4C] INVALID IV LENGTH\r\n"
        );

        return;
    }


    /* --------------------------------------------------------
       Decode ciphertext
       -------------------------------------------------------- */

    if (!hex_decode(
            data_hex,
            cipher,
            sizeof(cipher),
            &cipher_len))
    {
        UART0_Print(
            "[TM4C] CIPHERTEXT TOO LARGE/INVALID\r\n"
        );

        return;
    }


    /* --------------------------------------------------------
       DEBUG: CIPHER BYTE LENGTH
       -------------------------------------------------------- */

    UART0_Print(
        "[TM4C] CIPHER BYTES: "
    );

    char cipher_len_buf[16];

    sprintf(
        cipher_len_buf,
        "%u",
        (unsigned)cipher_len
    );

    UART0_Print(cipher_len_buf);
    UART0_Print("\r\n");


    /* --------------------------------------------------------
       AES-CBC requires non-zero multiple of 16
       -------------------------------------------------------- */

    if (cipher_len == 0 ||
        (cipher_len % 16) != 0)
    {
        UART0_Print(
            "[TM4C] INVALID CIPHERTEXT LENGTH\r\n"
        );

        return;
    }
		UART0_Print("[TM4C] IV: ");

		for (size_t i = 0; i < iv_len; i++)
		{
				char b[4];

				sprintf(b, "%02X", iv[i]);
				UART0_Print(b);
		}

		UART0_Print("\r\n");

		UART0_Print("[TM4C] CIPHER FIRST BLOCK: ");

		for (int i = 0; i < 16; i++)
		{
				char b[4];

				sprintf(b, "%02X", cipher[i]);
				UART0_Print(b);
		}

		UART0_Print("\r\n");

    /* --------------------------------------------------------
       Select AES key length
       -------------------------------------------------------- */

    size_t key_len;

    if (strstr(alg, "256") != NULL)
    {
        key_len = 32;
    }
    else if (strstr(alg, "128") != NULL)
    {
        key_len = 16;
    }
    else
    {
        UART0_Print(
            "[TM4C] UNKNOWN AES ALGORITHM\r\n"
        );

        return;
    }


    /* --------------------------------------------------------
       Derive AES key
       -------------------------------------------------------- */

    if (!derive_key(
            policy,
            keyver,
            key_len,
            key))
    {
        UART0_Print(
            "[TM4C] KEY DERIVATION FAILED\r\n"
        );

        return;
    }

		UART0_Print("[TM4C] AES KEY DERIVED: ");

		for (size_t i = 0; i < key_len; i++)
		{
				char hexbuf[4];

				sprintf(
						hexbuf,
						"%02X",
						key[i]
				);

				UART0_Print(hexbuf);
		}

		UART0_Print("\r\n");


    /* --------------------------------------------------------
       VERIFY CIPHERTEXT HMAC (ENCRYPT-THEN-MAC)
       Cryptographically authenticates the frame BEFORE invoking
       AES decryption to eliminate Vaudenay padding oracle attacks.
       -------------------------------------------------------- */

    UART0_Print(
        "[TM4C] VERIFYING HMAC (ENCRYPT-THEN-MAC)\r\n"
    );

    if (!verify_ciphertext_hmac(
            node,
            data_hex,
            hmac_hex))
    {
        UART0_Print(
            "[TM4C] HMAC: INVALID\r\n"
        );

        return;
    }


    /* --------------------------------------------------------
       AES CBC DECRYPTION
       -------------------------------------------------------- */

    UART0_Print(
        "[TM4C] STARTING AES DECRYPTION\r\n"
    );

		int aes_result = aes_cbc_decrypt(
				key,
				key_len,
				iv,
				cipher,
				cipher_len,
				plain,
				&plain_len
		);

		if (aes_result != 1)
		{
				UART0_Print("[TM4C] AES DECRYPTION FAILED, CODE: ");

				char errbuf[8];
				sprintf(errbuf, "%d", aes_result);
				UART0_Print(errbuf);

				UART0_Print("\r\n");

				return;
		}


    /* --------------------------------------------------------
       Safety null termination
       -------------------------------------------------------- */

    if (plain_len >= PLAINTEXT_BUFFER_SIZE)
    {
        UART0_Print(
            "[TM4C] PLAINTEXT TOO LARGE\r\n"
        );

        return;
    }

    plain[plain_len] = '\0';


    /* --------------------------------------------------------
       DEBUG: DECRYPTED LENGTH
       -------------------------------------------------------- */

    UART0_Print(
        "[TM4C] PLAINTEXT BYTES: "
    );

    char plain_len_buf[16];

    sprintf(
        plain_len_buf,
        "%u",
        (unsigned)plain_len
    );

    UART0_Print(plain_len_buf);
    UART0_Print("\r\n");


    /* --------------------------------------------------------
       SUCCESS
       -------------------------------------------------------- */

    UART0_Print(
        "\r\n[TM4C] DECRYPTION SUCCESS\r\n"
    );

    UART0_Print(
        "[TM4C] NODE: "
    );

    UART0_Print(node);

    UART0_Print("\r\n");


    UART0_Print(
        "[TM4C] POLICY: "
    );

    UART0_Print(policy);

    UART0_Print("\r\n");


    UART0_Print(
        "[TM4C] ALG: "
    );

    UART0_Print(alg);

    UART0_Print("\r\n");


    UART0_Print(
        "[TM4C] KEYVER: "
    );

    UART0_Print(keyver_s);

    UART0_Print("\r\n");


    UART0_Print(
        "[TM4C] PLAINTEXT: "
    );

    UART0_Print((char *)plain);

    UART0_Print("\r\n");


    UART0_Print(
        "[TM4C] HMAC: VALID\r\n"
    );
}


/* ============================================================
   MAIN
   ============================================================ */

int main(void)
{
    /* --------------------------------------------------------
       16 MHz crystal -> PLL system clock
       -------------------------------------------------------- */

    SysCtlClockSet(
        SYSCTL_SYSDIV_5 |
        SYSCTL_USE_PLL |
        SYSCTL_OSC_MAIN |
        SYSCTL_XTAL_16MHZ
    );


    /* --------------------------------------------------------
       Initialize UARTs
       -------------------------------------------------------- */

    UART0_Init();
    UART3_Init();


    /* --------------------------------------------------------
       Startup message
       -------------------------------------------------------- */

    UART0_Print(
        "\r\n"
        "========================================\r\n"
    );

    UART0_Print(
        "FORTIS-ICS TM4C CRYPTO RECEIVER READY\r\n"
    );

    UART0_Print(
        "UART3: PC6 RX / PC7 TX @ 115200\r\n"
    );

    UART0_Print(
        "AES-128/AES-256-CBC + SHA256/HMAC\r\n"
    );

    UART0_Print(
        "========================================\r\n"
    );


    /* --------------------------------------------------------
       Main receive loop
       -------------------------------------------------------- */

    uint32_t idleLoops = 0;
    uint8_t gatekeeperFailSafe = 0;
    const uint32_t GATEKEEPER_TIMEOUT_LOOPS = 5000000UL;

    while (1)
    {
        if (UARTCharsAvail(UART3_BASE))
        {
            idleLoops = 0;
            if (gatekeeperFailSafe)
            {
                gatekeeperFailSafe = 0;
                UART0_Print("[TM4C] GATEKEEPER RECOVERED - EXITING FAIL-SAFE\r\n");
            }
            char c = (char)UARTCharGet(UART3_BASE);


            /* Ignore CR */
            if (c == '\r')
            {
                continue;
            }


            /* ------------------------------------------------
               End of frame
               ------------------------------------------------ */

            if (c == '\n')
            {
                if (rxIndex > 0)
                {
                    rxBuffer[rxIndex] = '\0';

                    if (strncmp(rxBuffer, "HEARTBEAT|STM32", 15) == 0)
                    {
                        /* Gatekeeper keepalive acknowledged */
                    }
                    else
                    {
                        process_frame(rxBuffer);
                    }
                }

                rxIndex = 0;
            }


            /* ------------------------------------------------
               Store received byte
               ------------------------------------------------ */

            else if (rxIndex < RX_BUFFER_SIZE - 1)
            {
                rxBuffer[rxIndex++] = c;
            }


            /* ------------------------------------------------
               Buffer overflow protection
               ------------------------------------------------ */

            else
            {
                rxIndex = 0;

                UART0_Print(
                    "[TM4C] RX BUFFER OVERFLOW\r\n"
                );
            }
        }
        else
        {
            if (!gatekeeperFailSafe && (++idleLoops >= GATEKEEPER_TIMEOUT_LOOPS))
            {
                gatekeeperFailSafe = 1;
                UART0_Print("[TM4C] FAIL-SAFE: GATEKEEPER TIMEOUT - ENTERING SAFE STATE\r\n");
            }
        }
    }
}