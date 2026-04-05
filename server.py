import http.server
import json
import os
import urllib.parse

PORT = 8000
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = os.path.join(BASE_DIR, "frames")
LABELS_DIR = os.path.join(BASE_DIR, "labels")
ANNOTATED_DIR = os.path.join(BASE_DIR, "annotated_frames")

os.makedirs(LABELS_DIR, exist_ok=True)
os.makedirs(ANNOTATED_DIR, exist_ok=True)


class AnnotationHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "":
            self.serve_file("annotator.html", "text/html")
        elif path == "/api/images":
            self.send_image_list()
        elif path.startswith("/api/annotations/"):
            filename = path.split("/api/annotations/")[1]
            self.send_annotation(filename)
        elif path == "/api/progress":
            self.send_progress()
        elif path.startswith("/frames/"):
            filepath = os.path.join(BASE_DIR, path.lstrip("/"))
            if os.path.exists(filepath):
                self.serve_file(filepath, "image/jpeg")
            else:
                self.send_error(404)
        else:
            self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/annotations/"):
            filename = path.split("/api/annotations/")[1]
            content_length = int(self.headers["Content-Length"])
            body = self.rfile.read(content_length)
            self.save_annotation(filename, body)
        else:
            self.send_error(404)

    def serve_file(self, filepath: str, content_type: str) -> None:
        if not os.path.isabs(filepath):
            filepath = os.path.join(BASE_DIR, filepath)
        try:
            with open(filepath, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))   # ← fix: str()
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_error(404)

    def send_image_list(self) -> None:
        images = sorted(
            [f for f in os.listdir(FRAMES_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
        )
        self.send_json(images)

    def send_annotation(self, image_filename: str) -> None:
        label_file = os.path.splitext(image_filename)[0] + ".txt"
        label_path = os.path.join(LABELS_DIR, label_file)
        annotations = []
        if os.path.exists(label_path):
            with open(label_path, "r") as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) == 5:
                        annotations.append({
                            "class_id": int(parts[0]),
                            "x_center": float(parts[1]),
                            "y_center": float(parts[2]),
                            "width": float(parts[3]),
                            "height": float(parts[4]),
                        })
        self.send_json(annotations)

    def save_annotation(self, image_filename: str, body: bytes) -> None:
        import base64
        data = json.loads(body)

        if isinstance(data, list):
            annotations = data
            image_data = None
        else:
            annotations = data.get("annotations", [])
            image_data = data.get("image_data")

        label_file = os.path.splitext(image_filename)[0] + ".txt"
        label_path = os.path.join(LABELS_DIR, label_file)

        if not annotations:
            if os.path.exists(label_path):
                os.remove(label_path)
        else:
            with open(label_path, "w") as f:
                for ann in annotations:
                    f.write(
                        f"{ann['class_id']} "
                        f"{ann['x_center']:.6f} "
                        f"{ann['y_center']:.6f} "
                        f"{ann['width']:.6f} "
                        f"{ann['height']:.6f}\n"
                    )

        # Save annotated image with bounding boxes drawn on it
        if image_data and image_data.startswith("data:image/jpeg;base64,"):
            base64_data = image_data.replace("data:image/jpeg;base64,", "")
            image_bytes = base64.b64decode(base64_data)
            annotated_path = os.path.join(ANNOTATED_DIR, image_filename)
            with open(annotated_path, "wb") as f:
                f.write(image_bytes)

        self.send_json({"status": "ok", "file": label_file})

    def send_progress(self) -> None:
        total_images = len(
            [f for f in os.listdir(FRAMES_DIR) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
        )
        labeled = len([f for f in os.listdir(LABELS_DIR) if f.endswith(".txt")])
        self.send_json({"total": total_images, "labeled": labeled})

    def send_json(self, data: object) -> None:
        content = json.dumps(data).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))       # ← fix: str()
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:  # type: ignore[override]
        if "/api/" in str(args[0]):
            return
        super().log_message(format, *args)


if __name__ == "__main__":
    print(f"YOLO Annotation Server")
    print(f"  Frames:    {FRAMES_DIR}")
    print(f"  Labels:    {LABELS_DIR}")
    print(f"  Annotated: {ANNOTATED_DIR}")
    print(f"  Open:      http://localhost:{PORT}")
    print(f"  Press Ctrl+C to stop\n")

    with http.server.HTTPServer(("", PORT), AnnotationHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")