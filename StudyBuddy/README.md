# StudyBuddy – AI-Powered Personalized Learning Assistant

## 1. Project Description
StudyBuddy is a web-based learning platform developed using Python Flask and SQLite. It helps students practise quizzes, identify weak topics, track learning progress and get assistance through an AI Tutor.

## 2. Technologies Used
- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Ollama (AI Tutor)

## 3. Main Features
- Student Registration and Login
- Admin Login and Dashboard
- Course Enrolment
- Subject-wise Practice Quizzes
- Quiz Results and Performance Tracking
- Weak Topic Identification
- AI Tutor
- Chat History
- Student Profile
- Password Reset

## 4. Project Setup

### Step 1: Install Python
Install Python on your computer.

### Step 2: Open the Project
Open the StudyBuddy folder in Visual Studio Code.

### Step 3: Create a Virtual Environment
```bash
python -m venv .venv
```

### Step 4: Activate the Virtual Environment
For Windows PowerShell:
```powershell
.venv\Scripts\Activate
```

### Step 5: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 6: Run the Application
```bash
python app.py
```

### Step 7: Open in Browser
Visit:
http://127.0.0.1:5000

## 5. AI Tutor Setup
The AI Tutor uses Ollama. Install Ollama and ensure the required model is available:

```bash
ollama pull qwen3.5:4b
```

Start Ollama before using the AI Tutor.

## 6. Database
StudyBuddy uses SQLite for storing student details, courses, quiz questions, quiz attempts and chat history.

## 7. Project Objective
The main objective is to provide students with a personalized learning environment that supports practice, performance analysis and AI-assisted learning.