# Holiday Gift Planner

A desktop application built for SDEV 265 by The Computer Scientists. Use it to organize holiday gifts by recipient, track purchases, and stay within a budget. The app uses Python and Tkinter and saves gift lists locally as JSON files.

## Features

- Add recipients and their gifts. Edit gift names and prices or delete a gift after confirmation.
- Toggle purchase status and see purchased gifts highlighted in the table.
- View the budget, planned total, and balance across all recipients. The balance card shows how far the plan exceeds the budget.
- Save and reopen gift lists as local JSON files. Invalid files leave the current list intact.
- Get a prompt before closing or opening another list with unsaved changes.
- View the opening animation, or skip it by clicking or pressing **Esc**.

## Run the Windows executable

When a Windows build is available on the repository’s **Releases** page, download `Holiday Gift Planner.exe` from **Assets** and double-click it. Python and the logo and animation are bundled with the executable.

## Run from source on Windows

Install Python 3.12 with Tkinter and clone or download this repository. Run the following commands in PowerShell from the folder that contains `app.py` and `assets`.

```powershell
py -3.12 -m pip install Pillow
py -3.12 app.py
```
## Run from Source on Mac (VS Code)

1. Download the project files from GitHub and open the folder in Visual Studio Code.
2. Open the VS Code terminal by selecting Terminal > New Terminal.
3. Make sure Python 3 is installed by entering:

   `python3 --version`

4. To enable the application's visual features, install Pillow by entering:

   `python3 -m pip install Pillow`

5. Run the application by entering:

   `python3 app.py`

The Holiday Gift Planner should now open and be ready to use.

**Note:** Pillow is optional. The application works without it, but Pillow is needed for the logo, opening animation, and rounded buttons. Make sure the image files are also included in the assets folder.

Pillow loads the header logo and opening animation and draws the rounded buttons. The project uses `assets/HGP_LOGO.jpeg` and `assets/HGP_LOGO_GIF.gif` for the logo and animation.

## How to use the planner

1. **Set your budget.** Click **Set Budget**, enter an amount such as `50.00`, and click **Save Budget**.
2. **Add a recipient.** Click **+ Add Person**, enter their name, and select them in the **People** panel.
3. **Add a gift.** Click **+ Add Gift**, enter a name and price, and click **Add Gift** in the dialog. Select a different person to view or add gifts for them.
4. **Track purchases and make changes.** Select a gift and click **Toggle Purchased** to switch its purchase status. Click **Edit Gift** to change the name or price, or choose **Delete Gift** and confirm the removal.
5. **Check your totals.** **Planned** includes all gifts across all recipients, including purchased gifts. **Remaining** shows how much of the budget is left. If the planned total exceeds the budget, the card shows **Over budget by** and the difference.
6. **Save and reopen your list.** Click **Save List** and choose where to save the JSON file. To continue later, click **Open List** and select that file. The app prompts you before closing or opening another list if you have unsaved changes.

## Build the Windows executable

Run the following commands from the same project folder on Windows.

```powershell
py -3.12 -m pip install Pillow pyinstaller
py -3.12 -m PyInstaller --onefile --windowed --name "Holiday Gift Planner" --add-data "assets:assets" app.py
```

Open `dist/Holiday Gift Planner.exe` to launch the packaged app. The build includes Python, Pillow, and the two assets. Use **Save List** to choose where to store your JSON file.

## Quick test

1. Start the executable and check that the opening animation plays and the header logo appears. Relaunch and press **Esc** to check that the animation can be skipped.
2. Set a $50 budget and add a $15 gift for one recipient and a $20 gift for another. The planned total should be $35 and the remaining balance $15.
3. Toggle a gift to Purchased and back. Edit its price and verify the totals update. Open **Edit Gift**, click **Delete Gift**, and check both options in the confirmation.
4. Save a list, close the app, then relaunch and reopen the JSON file. Verify the recipients, gift prices, purchase statuses, and budget.
5. Change the list and close the window. Choose **Cancel** in the unsaved-changes prompt and verify the list stays open.

## Team

| Member | Role |
|---|---|
| Nicolette Skudrzik | Group Leader |
| Thawng Sang | Planning and Design |
| Henry Escoto | Python Programming |
| Mason Corbin | Testing |
| Billy Parrish | Documentation |

## DevOps Toolchain

- GitHub stores project files and tracks changes.
- GitHub Issues is enabled for tasks and bug reports.
- Discord and IvyLearn support team communication.
- IBM Cloud Toolchains was used during project setup.
