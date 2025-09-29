import cv2
import argparse
import time
import threading
import numpy as np
import qrcode
import requests
from PIL import Image
import io


#baseUrl = "https://excel-magic-mirror-backend-689583901032.us-central1.run.app/"

requiredSmileCount = 2
max_width = 1920
max_height = 1080
overlay = None

overlay1 = cv2.imread('Frame58.png', cv2.IMREAD_UNCHANGED)
overlay2 = cv2.imread('Frame58.png', cv2.IMREAD_UNCHANGED)
numOfFrames = 2
currFrameIndex = 0

uploadingImage = False
justUploadedImage = False
uploadSuccess = True
spinnerStep = 0
image_url = None

def set_new_overlay_image():
    print("Setting new overlay image")
    global overlay
    global currFrameIndex
    if(currFrameIndex == 0):
        overlay = overlay2
        currFrameIndex = 1
    else:
        overlay = overlay1
        currFrameIndex = 0

def overlay_image(frame):
    frame_height, frame_width, _ = frame.shape
    overlay_resized = cv2.resize(overlay, (frame_width, frame_height))

    rows, cols, channels = overlay_resized.shape
    alpha_s = overlay_resized[:, :, 3] / 255.0
    alpha_l = 1.0 - alpha_s
    for c in range(0, 3):
        frame[0:rows, 0:cols, c] = (alpha_s * overlay_resized[:, :, c] +
                                    alpha_l * frame[0:rows, 0:cols, c])
    return frame

ap = argparse.ArgumentParser()
ap.add_argument("-v", "--video", help="path to the (optional) video file")
args = vars(ap.parse_args())
if not args.get("video", False):
    camera = cv2.VideoCapture(0)
else:
    camera = cv2.VideoCapture(args["video"])

face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
smile_cascade = cv2.CascadeClassifier('haarcascade_smile.xml')

countdown_val = 3
countdown_active = False
frame = None
img_png_bytes = None
img_decoded_bytes = None
img_just_taken = False
taking_image = False
filename = ""
lastFaceSeenAt = time.time()

def lighten_frame(frame, factor=1.5):
    frame_np = np.array(frame, dtype=np.float32)
    brightened_frame = np.clip(frame_np * factor, 0, 255).astype(np.uint8)
    return brightened_frame

def draw_timer(frame, countdown):
    if(countdown <= 0):
        countdown = 0
        return
    cv2.circle(frame, (frame.shape[1] // 2, frame.shape[0] // 2), 100, (255, 255, 255), 2)
    cv2.putText(frame, str(countdown), (frame.shape[1] // 2 - 20, frame.shape[0] // 2 + 10),
                cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 2, cv2.LINE_AA)

def detect_smile(gray, frame):
    global lastFaceSeenAt, taking_image, countdown_active, img_just_taken

    if(img_just_taken or taking_image or countdown_active):
        return False

    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))

    if len(faces) < 1:
        return False
    else:
        lastFaceSeenAt = time.time()
        for (x, y, w, h) in faces:
            roi_gray = gray[y:y+h, x:x+w]
            roi_color = frame[y:y+h, x:x+w]
            smiles = smile_cascade.detectMultiScale(roi_gray, scaleFactor=1.05, minNeighbors=15, minSize=(25, 25))
            if(len(smiles) < requiredSmileCount and len(faces) >= requiredSmileCount):
                if(not taking_image and not countdown_active and not img_just_taken):
                    cv2.putText(frame, f"Smile to take a picture", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            elif len(smiles) >= requiredSmileCount:
                return True

        if len(faces) < requiredSmileCount:
            if(not taking_image and not countdown_active and not img_just_taken):
                cv2.putText(frame, f"Bring {requiredSmileCount} smiles to take a picture", (100,100),cv2.FONT_HERSHEY_SIMPLEX,1,(255, 0, 0),2,cv2.LINE_AA)
    return False

def capture_and_save(frame):
    global img_png_bytes, img_decoded_bytes, img_just_taken, filename

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = f"smile_{timestamp}.png"
    print(f"Image saving as {filename}")
    _, img_encoded = cv2.imencode('.png', frame)
    img_png_bytes = img_encoded.tobytes()
    cv2.imwrite(f"locals/{filename}", frame)
    img_decoded_bytes = cv2.imdecode(np.frombuffer(img_png_bytes, np.uint8), cv2.IMREAD_COLOR)
    img_just_taken = True

    upload_image_to_server()
    # image_url = upload_image_to_server()
    # if image_url:
    #     display_qr_code(image_url)
    #     print('QR code displayed')
    return filename


# def close_window_after_delay(window_name, delay=5000):
#     """Closes a specified OpenCV window after a delay."""
#     cv2.waitKey(delay)
#     cv2.destroyWindow(window_name)

def display_qr_code(image_url):

    global uploadingImage, justUploadedImage, uploadSuccess, frame

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=5,
        border=4,
    )
    print('URL:', image_url)
    qr.add_data(image_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    # Ensure the image is in RGB format before converting to a NumPy array
    img = img.convert('RGB')

    # Convert PIL image to OpenCV-compatible format
    img = np.array(img)
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR) # Convert from RGB to BGR

    # Create a window and display the QR code
    for i in range(10, 0, -1):
        # Show remajning time
        cv2.putText(img, f"QR code will close in {i} seconds", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        cv2.imshow('Video', img)
        cv2.waitKey(1000) & 0xFF == ord('q')
        print(i)


    uploadingImage = False
    justUploadedImage = False
    uploadSuccess = False

    print('QR code displayed')
    return

    # # Set a mouse callback to detect when the window is closed
    # cv2.setMouseCallback('QR Code', mouse_callback)

def mouse_callback(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        # Assuming you want to close the QR code window when the user clicks
        cv2.destroyWindow('QR Code')
        # Resume face detection
        # You might need to set a flag or directly call the face detection function here
        print("QR Code window closed. Resuming face detection...")

def countdown_timer():
    global countdown_val, countdown_active, frame, img_just_taken, taking_image
    for i in range(3, 0, -1):
        time.sleep(1)
        print(i)
        countdown_val -= 1
        if(countdown_val == 0):
            countdown_active = False
            taking_image = True
            time.sleep(0.5)
            capture_and_save(frame)
            countdown_val = 3
            break

def create_spinner_frame(width, height, step):
    # Create a black background
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    # Calculate spinner properties
    center = (width // 2, height // 2)
    radius = min(width, height) // 4
    thickness = min(width, height) // 20
    # Draw spinner
    cv2.circle(frame, center, radius, (255, 255, 255), thickness)
    angle = step * 30  # Change spinner angle based on step
    end_point = (int(center[0] + radius * np.cos(np.radians(angle))),
                 int(center[1] + radius * np.sin(np.radians(angle))))
    cv2.line(frame, center, end_point, (255, 255, 255), thickness)
    return frame


def upload_image_to_server():
    global img_png_bytes, filename, baseUrl, uploadingImage, justUploadedImage, uploadSuccess, image_url
    url = f"{baseUrl}/image"

    img = Image.fromarray(cv2.cvtColor(img_decoded_bytes, cv2.COLOR_BGR2RGB))

    img_io = io.BytesIO()
    img.save(img_io, format='JPEG', quality=80) # Adjust quality as needed

    img_compressed_bytes = img_io.getvalue()

    files = {'image': (filename, img_compressed_bytes)}

    uploadingImage = True
    response = requests.post(url, files=files)

    # Check if the upload was successful
    if response.status_code == 200:
        # Parse the JSON response
        response_data = response.json()

        # Extract the URL from the JSON response
        image_url = response_data.get('image', {}).get('url')
        image_id = response_data.get('image', {}).get('id')

        if image_url:
            print('Image URL:', image_url)

            uploadingImage = False
            justUploadedImage = True
            uploadSuccess = True

            return image_url
        else:
            uploadingImage = False
            justUploadedImage = True
            uploadSuccess = False
            print('No URL found in the response')
            return None
    else:
        print('Failed to upload image', response.text)
        uploadingImage = False
        justUploadedImage = True
        uploadSuccess = False
        return None

def video_feed():
    global countdown_active, countdown_thread, countdown_val, frame, img_just_taken, overlay, lastFaceSeenAt, taking_image, uploadSuccess, uploadingImage, justUploadedImage, image_url
    while True:

        print("IN LOOP")

        if(img_just_taken):
            lightFrame = lighten_frame(img_decoded_bytes)
            cv2.imshow('Video', lightFrame)
            if cv2.waitKey(200) & 0xFF == ord('q'):
                break

            cv2.imshow('Video', img_decoded_bytes)
            img_just_taken = False
            if cv2.waitKey(3000) & 0xFF == ord('q'):
                break
            taking_image = False
            set_new_overlay_image()

        # if(uploadingImage):
        #     spinner_frame = create_spinner_frame(max_width, max_height, spinnerStep)
        #     spinnerStep = (spinnerStep + 1) % 12
        #     cv2.imshow('Video', spinner_frame)
        #     if cv2.waitKey(100) & 0xFF == ord('q'):
        #         break
        #     continue

        # print("justUploadedImage", justUploadedImage)
        # print("uploadSuccess", uploadSuccess)
        # print("image_url", image_url)
        # print("uploadingImage", uploadingImage)
        if(justUploadedImage):
            if(uploadSuccess):
                print('Image uploaded successfully')
                display_qr_code(image_url)
            else:
                print('Failed to upload image')

        ret, frame = camera.read()
        if not ret:
            print("Error: Failed to capture frame")
            break
        frame = cv2.flip(frame,1)
        overlay = cv2.resize(overlay, (max_width, max_height))
        frame = overlay_image(frame)

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cv2.namedWindow('Video', cv2.WND_PROP_FULLSCREEN)
        cv2.setWindowProperty('Video', cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

        if detect_smile(gray, frame):
            if not countdown_active:
                countdown_active = True
                countdown_thread = threading.Thread(target=countdown_timer)
                countdown_thread.start()
                print("Smile detected! Capturing image in 3 seconds...")

        if( time.time() - lastFaceSeenAt > 6):
            frame = lighten_frame(frame, 0.3)

        if(countdown_active):
            draw_timer(frame, countdown_val)

        # print("Displaying frame")
        cv2.imshow('Video', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    camera.release()
    cv2.destroyAllWindows()

set_new_overlay_image()
video_feed()
