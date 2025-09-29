from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import math
import os

chars = "$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\\|()1{}[]?-_+~<>i!lI;:,\"^`'. "[::-1]
charArray = list(chars)
charLength = len(charArray)
interval = charLength / 256


scaleFactor = 0.09
oneCharWidth = 10
oneCharHeight = 18
font_size = 15
brightness_factor = 1.5
font_path = 'C:\\Windows\\Fonts\\lucon.ttf'  


input_path = "your_image.png"
output_txt = "local/Output.txt"
output_img = "local/final.jpeg"


os.makedirs("local", exist_ok=True)


im = Image.open(input_path)


enhancer = ImageEnhance.Brightness(im)
im = enhancer.enhance(brightness_factor)  


width, height = im.size
im = im.resize((int(scaleFactor * width), int(scaleFactor * height * (oneCharWidth / oneCharHeight))), Image.NEAREST)
width, height = im.size
pix = im.load()


fnt = ImageFont.truetype(font_path, font_size)

def getChar(inputInt):
    return charArray[math.floor(inputInt * interval)]


outputImage = Image.new('RGB', (oneCharWidth * width, oneCharHeight * height), color=(0, 0, 0))
d = ImageDraw.Draw(outputImage)


with open(output_txt, "w", encoding="utf-8") as text_file:
    for i in range(height):
        for j in range(width):
            r, g, b = pix[j, i]
            h = int(r / 3 + g / 3 + b / 3)
            pix[j, i] = (h, h, h)
            char = getChar(h)
            text_file.write(char)
            d.text((j * oneCharWidth, i * oneCharHeight), char, font=fnt, fill=(r, g, b))
        text_file.write('\n')


outputImage.save(output_img)



def getChar(inputInt):
    return charArray[math.floor(inputInt * interval)]
