import cv2
import os

video_path = r"c:\Users\chuvo\OneDrive\Documents\Yolo\acident.mp4"
output_dir = r"c:\Users\chuvo\OneDrive\Documents\Yolo\frames"

os.makedirs(output_dir, exist_ok=True)

cap = cv2.VideoCapture(video_path)

fps = cap.get(cv2.CAP_PROP_FPS)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

print(f"Video info:")
print(f"  FPS: {fps}")
print(f"  Total frames: {total_frames}")
print(f"  Resolution: {width}x{height}")
print(f"  Duration: {total_frames/fps:.2f} seconds")
print(f"\nExtracting all {total_frames} frames...")

count = 0
while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    filename = os.path.join(output_dir, f"frame_{count:05d}.jpg")
    cv2.imwrite(filename, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
    count += 1
    
    if count % 100 == 0:
        print(f"  Extracted {count}/{total_frames} frames...")

cap.release()
print(f"\nDone! Extracted {count} frames to: {output_dir}")
