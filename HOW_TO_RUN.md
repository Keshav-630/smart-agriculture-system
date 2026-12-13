# How to run the Smart Agriculture project in VS Code (Windows)

The first setup takes about 10 minutes and needs internet. After that, starting it takes under a minute.

## 1. Install these once

| Program | Where to get it | Important |
|---|---|---|
| VS Code | https://code.visualstudio.com | |
| Python 3.11 or newer (64-bit) | https://www.python.org/downloads | On the first install screen, tick **"Add python.exe to PATH"** |
| Node.js LTS (22 or newer) | https://nodejs.org | Keep the default options |

If VS Code was open while you installed these, close and reopen it.

## 2. Open the project

1. Right-click the zip file and choose **Extract All**. Don't run the project from inside the zip.
2. In VS Code choose **File > Open Folder** and select the extracted `smart-agriculture` folder. It is the right one if you can see `backend`, `frontend` and `start.bat` on the left.
3. If VS Code asks whether you trust the authors, choose **Yes**.

## 3. Open a terminal

1. Choose **Terminal > New Terminal**.
2. Click the small arrow **v** next to the **+** in the terminal panel and choose **Command Prompt**. (PowerShell can block `npm`.)
3. Check the installs. Each command should print a version number:

```
python --version
node --version
```

## 4. Start the backend (terminal 1)

```
cd backend
python -m pip install -r requirements.txt
python app.py
```

The first start trains the AI model, so give it a minute. Wait until it shows `Running on http://127.0.0.1:5000`. **Leave this terminal open.**

## 5. Start the website (terminal 2)

Open a second **Command Prompt** terminal with the arrow next to **+**, then:

```
cd frontend
npm install
npm run dev
```

Wait until it shows `Local: http://localhost:5173/`. **Leave this terminal open too.**

## 6. Open the website

Open http://localhost:5173 in Chrome or Edge. Use this address, not port 5000: port 5000 is only the backend.

You should see the dashboard with values that change every few seconds. In the chatbot, choose **English** or **ಕನ್ನಡ** and ask a question.

## Stop it and start it again

- **Stop:** click each terminal and press **Ctrl + C**.
- **Start again:** the install commands are not needed the second time.
  - Terminal 1: `cd backend`, then `python app.py`
  - Terminal 2: `cd frontend`, then `npm run dev`

**Shortcut:** double-click `start.bat` in the project folder. It does steps 4 and 5 and opens the website. Use either this or the VS Code terminals, not both at once.

## If something goes wrong

| Problem | Fix |
|---|---|
| `python` is not recognized, or the Microsoft Store opens | Install Python again and tick "Add python.exe to PATH", then reopen VS Code |
| `npm` is not recognized | Install Node.js, then reopen VS Code |
| `running scripts is disabled on this system` | You are in PowerShell. Use a **Command Prompt** terminal (step 3) |
| `No module named flask` | In the `backend` folder, run `python -m pip install -r requirements.txt` again |
| `The system cannot find the path specified` | The terminal is in the wrong folder. Open a new terminal and start the step again |
| `Port 5000 is already in use` | An old copy is running. Close its terminal or window, then try again |
| The website opens but shows no data, or the chatbot gives an error | The backend is not running. Check terminal 1 |
| The website shows a different port, such as 5174 | Port 5173 was busy. Open the address shown in the terminal |
| Weather is not live | Check the internet connection. The rest still works |

## On a Mac or Linux

Use the same steps, with `python3` instead of `python`. `start.bat` works only on Windows.

More about the project: see `README.md`.
