
import os
import json
import secrets
import subprocess
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from tkinter import Tk, messagebox

HOST = "127.0.0.1"
PORT = 8765

# Generate a private token whenever the agent starts
TOKEN = secrets.token_urlsafe(32)


def ask_permission(action):
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    approved = messagebox.askyesno(
        "SKY AI AGENT - Permission",
        f"SKY wants permission to perform this action:\n\n"
        f"{action}\n\n"
        "Do you allow this action?"
    )

    root.destroy()
    return approved


def perform_action(action):
    if action == "open_chrome":
        if not ask_permission("Open Google Chrome"):
            return "Action denied by user."

        webbrowser.open("https://www.google.com")
        return "Chrome request completed."

    if action == "open_notepad":
        if not ask_permission("Open Windows Notepad"):
            return "Action denied by user."

        subprocess.Popen(["notepad.exe"])
        return "Notepad opened."

    return "This action is not allowed."


class SKYHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {
                "status": "online",
                "agent": "SKY AI AGENT Desktop"
            })
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/action":
            self.send_json(404, {"error": "Not found"})
            return

        if self.headers.get("X-SKY-TOKEN") != TOKEN:
            self.send_json(401, {"error": "Unauthorized"})
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 4096:
                self.send_json(413, {"error": "Request too large"})
                return

            data = json.loads(self.rfile.read(length))
            action = data.get("action", "")

            result = perform_action(action)

            self.send_json(200, {
                "status": "success",
                "result": result
            })

        except Exception as error:
            self.send_json(400, {
                "status": "error",
                "message": str(error)
            })


if __name__ == "__main__":
    print("SKY AI AGENT Desktop starting...")
    print("Local address:", f"http://{HOST}:{PORT}")
    print("Private token:", TOKEN)

    server = HTTPServer((HOST, PORT), SKYHandler)
    print("SKY Desktop Agent is ready.")
    server.serve_forever()
