import cv2
import numpy as np

# Load the image (frame with black center)
img = cv2.imread('Frame58.png')

# Convert to BGRA (adds alpha channel)
img_bgra = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)

# Create mask where black pixels are found (tweak threshold as needed)
black_mask = np.all(img == [0, 0, 0], axis=-1)

# Set alpha to 0 (transparent) where black is found, else 255 (opaque)
img_bgra[black_mask, 3] = 0
img_bgra[~black_mask, 3] = 255

# Save the new image
cv2.imwrite('frame_transparent.png', img_bgra)
