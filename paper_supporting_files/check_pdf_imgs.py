import fitz

doc = fitz.open('FORTIS_ICS_IEEE_Research_Report_FINAL_ALIGNED.pdf')
print('Research Report pages:', len(doc))
for i, page in enumerate(doc):
    imgs = page.get_images()
    if imgs:
        print(f'Page {i+1}: {len(imgs)} images')
        for j, img in enumerate(imgs):
            base_image = doc.extract_image(img[0])
            w = base_image['width']
            h = base_image['height']
            ext = base_image['ext']
            b_len = len(base_image['image'])
            print(f'   Image {j+1}: ext={ext}, size={w}x{h}, bytes={b_len}')
