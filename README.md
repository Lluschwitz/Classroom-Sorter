# 🏫 Classroom Sorter

A browser-based tool for teachers and administrators to automatically assign students to classrooms. It uses **Constraint Programming** to ensure class sizes are balanced while satisfying specific rules (e.g., separating students who don't get along).

Built with **Python**, **Streamlit**, and **Google OR-Tools**.

## 🚀 Features

* **Cross-Platform:** Runs in the browser (Chrome, Safari, Edge) on Windows, Mac, or Linux. No installation required for end-users if deployed.
* **Smart Balancing:** Automatically minimizes the difference in class sizes.
* **Custom Rules:**
    * ↔️ **Separate:** Ensure Student A and Student B are not in the same class.
    * 🔗 **Together:** Ensure Student A and Student B are always in the same class.
    * 📌 **Assign to Room:** Force a specific student into a specific room.
* **Export Data:** Download the final assignments as a `.csv` file for Excel or Sheets.

## 🛠️ Installation & Local Run

If you want to run this app on your own computer, follow these steps:

### Prerequisites
* Python 3.8 or higher installed.

### Steps

1.  **Clone or Download this repository:**
    ```bash
    git clone [https://github.com/Lluschwitz/Classroom-Sorter](https://github.com/Lluschwitz/Classroom-Sorter)
    cd classroom-sorter
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Run the App:**
    ```bash
    streamlit run streamlit_sorter.py
    ```

4.  The app will automatically open in your default web browser (usually at `http://localhost:8501`).

## ☁️ Deployment (How to share with Mac/Windows users)

To share this with users without asking them to install Python:

1.  Push this code to a **GitHub** repository.
2.  Go to [Streamlit Community Cloud](https://share.streamlit.io/).
3.  Log in and click **"New App"**.
4.  Select your repository, branch, and the main file path (`streamlit_sorter.py`).
5.  Click **Deploy**.

You will get a URL (e.g., `https://your-classroom-sorter.streamlit.app`) that you can send to any Mac or Windows user.

## 📂 Project Structure

* `streamlit_sorter.py`: The main application file containing the UI and the solver logic.
* `requirements.txt`: List of Python libraries required to run the app.

## 🧩 How It Works

This application uses **Google OR-Tools**, a powerful optimization library. It treats the classroom assignment as a mathematical constraint satisfaction problem (CSP).
1.  It attempts to solve the problem with strict balance limits (max difference of 1).
2.  If that is impossible due to your constraints (e.g., "Separate" rules forcing an imbalance), it relaxes the limits until a solution is found.
3.  If no "Perfect" solution exists, it switches to "Fallback Mode" to find the best possible compromise.

## 📄 License

This project is open-source. Feel free to modify and distribute it.