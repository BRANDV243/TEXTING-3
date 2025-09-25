from flask import Flask, request, render_template_string, jsonify
import requests
from threading import Thread, Event
import time
import random
import string

app = Flask(__name__)
app.debug = True

# HTTP headers for Facebook requests
headers = {
    'Connection': 'keep-alive',
    'Cache-Control': 'max-age=0',
    'Upgrade-Insecure-Requests': '1',
    'user-agent': 'Mozilla/5.0 (Linux; Android 11; TECNO CE7j) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/101.0.4951.40 Mobile Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    'Accept-Encoding': 'gzip, deflate',
    'Accept-Language': 'en-US,en;q=0.9',
    'referer': 'https://www.google.com/'
}

# Store stop events and threads
stop_events = {}
threads = {}

def send_messages(cookies, thread_id, hater_name, time_interval, messages, task_id):
    stop_event = stop_events[task_id]
    while not stop_event.is_set():
        for message1 in messages:
            if stop_event.is_set():
                break
            for cookie in cookies:
                api_url = f'https://graph.facebook.com/v15.0/t_{thread_id}/'
                message = f"{hater_name} {message1}"
                try:
                    response = requests.post(api_url, data={'message': message}, headers=headers, cookies=cookie)
                    if response.status_code == 200:
                        print(f"[SUCCESS] {message} sent via {cookie}")
                    else:
                        print(f"[FAILED] {message} via {cookie} | Status: {response.status_code}")
                except Exception as e:
                    print(f"[ERROR] {e}")
                time.sleep(time_interval)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Handle cookies
        cookie_option = request.form.get("cookieOption")
        if cookie_option == "single":
            cookies = [request.form.get("singleCookie")]
        else:
            cookie_file = request.files['cookieFile']
            cookies = cookie_file.read().decode().strip().splitlines()

        # Get other inputs
        thread_id = request.form.get("threadId")
        hater_name = request.form.get("haterName")
        time_interval = int(request.form.get("time"))
        txt_file = request.files['txtFile']
        messages = txt_file.read().decode().splitlines()

        # Start task
        task_id = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
        stop_events[task_id] = Event()
        thread = Thread(target=send_messages, args=(cookies, thread_id, hater_name, time_interval, messages, task_id))
        threads[task_id] = thread
        thread.start()

        return f"Task started with ID: {task_id}"

    return render_template_string("""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Web Convo Bot</title>
<style>
body {background: url('https://i.ibb.co/5FxvVx8/enemy-bg.jpg') no-repeat center center fixed; background-size: cover; color: white; font-family: Arial;}
.container {max-width: 400px; margin: auto; padding: 20px; background: rgba(0,0,0,0.6); border-radius: 10px;}
input, select {width: 100%; padding: 10px; margin: 10px 0; border-radius: 5px; border: none;}
button {width: 100%; padding: 10px; border: none; border-radius: 5px; background: green; color: white; cursor: pointer;}
button.stop {background: red;}
</style>
</head>
<body>
<div class="container">
<h2>Web Convo Bot</h2>
<form method="post" enctype="multipart/form-data">
<label>Cookie Option:</label>
<select name="cookieOption" id="cookieOption" onchange="toggleCookieInput()">
<option value="single">Single Cookie</option>
<option value="multi">Multiple Cookies File</option>
</select>
<div id="singleCookieDiv">
<label>Enter Single Cookie:</label>
<input type="text" name="singleCookie">
</div>
<div id="multiCookieDiv" style="display:none;">
<label>Upload Cookies File (.txt):</label>
<input type="file" name="cookieFile">
</div>
<label>Hater Name:</label>
<input type="text" name="haterName" required>
<label>Thread UID/TID:</label>
<input type="text" name="threadId" required>
<label>Time Interval (seconds):</label>
<input type="number" name="time" required>
<label>Message File (.txt):</label>
<input type="file" name="txtFile" required>
<button type="submit">Run</button>
</form>
<hr>
<form method="post" action="/stop">
<label>Task ID to Stop:</label>
<input type="text" name="taskId" required>
<button type="submit" class="stop">Stop Task</button>
</form>
</div>
<script>
function toggleCookieInput() {
var opt = document.getElementById('cookieOption').value;
document.getElementById('singleCookieDiv').style.display = (opt==='single')?'block':'none';
document.getElementById('multiCookieDiv').style.display = (opt==='multi')?'block':'none';
}
</script>
</body>
</html>
""")

@app.route("/stop", methods=["POST"])
def stop_task():
    task_id = request.form.get("taskId")
    if task_id in stop_events:
        stop_events[task_id].set()
        return f"Task with ID {task_id} stopped."
    return f"No task found with ID {task_id}."

# Uptime ping route for Render worker
@app.route("/ping")
def ping():
    return jsonify({"status": "alive"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
