"""The pictures the console shows while it starts, before HOME: three, each drawn by another program.

    hekate      hekate's boot logo, bootloader/bootlogo.bmp. Shown when hekate starts Atmosphere by itself (bootwait not 0).
    atmosphere  Atmosphere's splash screen, inside atmosphere/package3. Shown when fusee.bin starts Atmosphere.
    logo        the Switch logo of the system, 308 x 350 in the middle of a black screen; an IPS patch for the vi sysmodule.

They are not part of a build on this computer: package3 and the place of the logo are known only on the
console, so Gen2 Installer puts them there (installer/source/core/splash.c) and keeps what was there before.
"""
SCREEN = (1280, 720)
LOGO = (308, 350)
SIZES = {'hekate': SCREEN, 'atmosphere': SCREEN, 'logo': LOGO}
NAMES = tuple(SIZES)                       # the order of the console's enum


def pixels(image, name):
    """RGB, row by row from the top, of a PIL image in the way the console stores this picture: whole screens are
    cropped to fill it and turned a quarter to the left (the panel stands upright), the logo keeps its shape on black."""
    from PIL import Image, ImageOps
    if name == 'logo':
        im = Image.new('RGB', LOGO)
        small = ImageOps.contain(image, LOGO, Image.Resampling.LANCZOS)
        im.paste(small, ((LOGO[0] - small.width) // 2, (LOGO[1] - small.height) // 2))
    else:
        im = ImageOps.fit(image, SCREEN, Image.Resampling.LANCZOS).transpose(Image.Transpose.ROTATE_90)
    return im.tobytes()
