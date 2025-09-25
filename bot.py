from flask import Flask, request, render_template_string, redirect, url_for
import requests, os, random, string, json, time
from threading import Thread, Event

app = Flask(__name__)
app.debug = True

headers = {
    'Connection': 'keep-alive',
    'Cache-Control': 'max-age=0',
    'Upgrade-Insecure-Requests': '1',
    ''user-agent': 'Mozilla/5.0 (Linux; Android 11; TECNO CE7j) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/101.0.4951.40 Mobile Safari/537.36',',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8'
}

stop_events = {}
threads = {}

# Parse raw cookies into dict
def parse_cookie(cookie_str):
    c = {}
    for pair in cookie_str.split(';'):
        if '=' in pair:
            k,v = pair.strip().split('=',1)
            c[k] = v
    return c

# Send messages function
def send_messages(cookies_list, uid_tid, haters_name, interval, messages, task_key):
    stop_event = stop_events[task_key]
    while not stop_event.is_set():
        for msg in messages:
            if stop_event.is_set(): break
            for cookie in cookies_list:
                try:
                    api_url = f'https://graph.facebook.com/v15.0/t_{uid_tid}/'
                    response = requests.post(api_url, data={'message': f"{haters_name} {msg}"}, headers=headers, cookies=cookie)
                    status = "SUCCESS" if response.status_code==200 else f"FAILED {response.status_code}"
                    print(f"[{status}] {msg} -> {uid_tid}")
                except Exception as e:
                    print(f"[ERROR] {e}")
                time.sleep(interval)

@app.route('/', methods=['GET','POST'])
def index():
    if request.method=='POST':
        option = request.form.get('cookieOption')
        cookies_list = []

        if option=='single':
            cookies_list=[parse_cookie(request.form.get('singleCookie'))]
        elif option=='multi_raw':
            file = request.files['rawCookiesFile']
            raw_cookies = file.read().decode().splitlines()
            cookies_list = [parse_cookie(c) for c in raw_cookies]
        else:
            file = request.files['cookieFile']
            cookies_list = json.load(file)

        uid_tid = request.form.get('uidTid')
        haters_name = request.form.get('hatersName')
        interval = int(request.form.get('timeInterval'))
        np_file = request.files['npFile']
        messages = np_file.read().decode().splitlines()

        task_key = ''.join(random.choices(string.ascii_letters+string.digits,k=8))
        stop_events[task_key]=Event()
        thread = Thread(target=send_messages, args=(cookies_list, uid_tid, haters_name, interval, messages, task_key))
        threads[task_key]=thread
        thread.start()
        return redirect(url_for('task_started', task_key=task_key))

    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Enemy Convo Bot</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.0.2/dist/css/bootstrap.min.css" rel="stylesheet">
<style>
body {background-image:url('https://i.ibb.co/Qd9cFfY/enemy-background.jpg'); background-size:cover; color:white;}
.container{max-width:650px; background:rgba(0,0,0,0.7); margin-top:30px; padding:25px; border-radius:15px;}
.form-control{background:transparent;color:white;border:1px solid #fff;}
.btn-submit{width:100%; margin-top:10px;}
h2{text-align:center;margin-bottom:20px;}
</style>
</head>
<body>
<div class="container">
<h2>Enemy Convo Messenger Bot</h2>
<form method="post" enctype="multipart/form-data">
<label>Cookie Option</label>
<select class="form-control" id="cookieOption" name="cookieOption" onchange="toggleCookieInput()" required>
<option value="single">Single Raw Cookie</option>
<option value="multi_raw">Multiple Raw Cookies File</option>
<option value="json_file">Cookie JSON File</option>
</select>
<div id="singleCookieInput" class="mb-3"><label>Single Raw Cookie</label><textarea class="form-control" name="singleCookie" rows="3"></textarea></div>
<div id="multiRawInput" class="mb-3" style="display:none;"><label>Raw Cookies File</label><input type="file" class="form-control" name="rawCookiesFile"></div>
<div id="cookieFileInput" class="mb-3" style="display:none;"><label>JSON Cookie File</label><input type="file" class="form-control" name="cookieFile"></div>
<div class="mb-3"><label>Haters Name</label><input type="text" class="form-control" name="hatersName" required></div>
<div class="mb-3"><label>UID/TID</label><input type="text" class="form-control" name="uidTid" required></div>
<div class="mb-3"><label>Time Interval (s)</label><input type="number" class="form-control" name="timeInterval" required></div>
<div class="mb-3"><label>Messages File (.txt)</label><input type="file" class="form-control" name="npFile" required></div>
<button type="submit" class="btn btn-primary btn-submit">Run</button>
</form>
<hr>
<h5>Stop Task</h5>
<form method="post" action="/stop">
<div class="mb-3"><label>Stop Key</label><input class="form-control" name="taskKey" required></div>
<button class="btn btn-danger btn-submit">Stop</button>
</form>
</div>
<script>
function toggleCookieInput(){
var opt=document.getElementById('cookieOption').value;
document.getElementById('singleCookieInput').style.display=(opt=='single')?'block':'none';
document.getElementById('multiRawInput').style.display=(opt=='multi_raw')?'block':'none';
document.getElementById('cookieFileInput').style.display=(opt=='json_file')?'block':'none';
}
</script>
</body>
</html>
''')

@app.route('/task/<task_key>')
def task_started(task_key):
    return f"<h2>Task Started!</h2><p>Stop Key: <b>{task_key}</b></p>"

@app.route('/stop', methods=['POST'])
def stop_task():
    key=request.form.get('taskKey')
    if key in stop_events: stop_events[key].set(); return f"<h3>Stopped: {key}</h3>"
    return "<h3>Invalid key!</h3>"

@app.route('/ping')
def ping(): return "Bot alive!"

if __name__=='__main__':
    port=int(os.environ.get("PORT",5000))
    app.run(host='0.0.0.0', port=port)
