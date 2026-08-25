from io import BytesIO

import qrcode

from app.core.config import settings


def qr_png_bytes(slug: str) -> bytes:
    url = f"{settings.public_url.rstrip('/')}/r/{slug}"
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")
    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()
