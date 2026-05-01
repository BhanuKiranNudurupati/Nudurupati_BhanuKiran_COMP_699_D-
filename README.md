# SMART STICKY NOTES

### Rule-Based Task Intelligence System

---

## OVERVIEW

Smart Sticky Notes is a dynamic task management system that goes beyond traditional to-do applications. Instead of relying only on manual prioritization, this system automatically evaluates and updates task priority based on real-time conditions such as deadlines, task categories, and task aging.

The core idea is to simulate how humans naturally prioritize work. Tasks become more important as deadlines approach, certain categories carry more weight, and older unfinished tasks gain urgency over time. This system captures all of these behaviors through a structured rule engine.

---

## CORE OBJECTIVE

The main goal of this project is to design a system that:

* Automatically determines task importance using multiple factors
* Continuously updates priorities as conditions change
* Provides transparency into how each priority is calculated
* Maintains a clean, visual, and interactive user interface

---

## KEY FEATURES

### TASK MANAGEMENT

* Create, edit, and delete sticky notes
* Define title, description, due date, and category
* Assign initial user priority score
* Mark tasks as completed or pending

### DYNAMIC PRIORITIZATION ENGINE

* Deadline-based escalation logic
* Category-based weighting system
* Aging-based priority increment
* Composite score calculation (0–100 scale)
* Automatic classification into High, Medium, Low

### PRIORITY CONTROL

* Manual override of system-generated priority
* Override locking mechanism (prevents recalculation)
* Reset option to re-enable automatic prioritization

### RULE CONFIGURATION (ROLE-BASED)

* Define deadline escalation thresholds
* Configure category weights
* Adjust aging parameters
* Apply rules dynamically to all future calculations

### ANALYTICS & VISUALIZATION

* Priority distribution charts
* Category breakdown analysis
* Timeline visualization of tasks
* Score component analysis
* Completion rate tracking

### DATA MANAGEMENT

* JSON-based storage (no external database required)
* Export tasks to JSON and CSV
* Import task datasets
* Multi-user support with role-based access

---

## SYSTEM ARCHITECTURE

The application is built using a **single-file architecture** in Python. All components including UI, logic, storage, and analytics are integrated into one Streamlit application.

### TECHNOLOGY STACK

* Python
* Streamlit
* Plotly
* Pandas
* NumPy

### DATA STORAGE

* Users → JSON file
* Tasks → JSON file
* Rules → JSON file

This design keeps the system lightweight and easy to deploy without additional infrastructure.

---

## PRIORITY CALCULATION MODEL

Each task is evaluated using a composite scoring model:

**Total Score = User Priority + Deadline Score + Category Weight + Aging Score**

### COMPONENTS

* **User Priority**
  Initial importance defined by the user

* **Deadline Score**
  Increases as due date approaches based on configured thresholds

* **Category Weight**
  Fixed score based on task type (Work, Academic, Personal, Urgent)

* **Aging Score**
  Gradual increase for tasks that remain incomplete over time

---

## CLASSIFICATION LOGIC

Based on the composite score:

* High Priority → Score ≥ 65
* Medium Priority → Score between 35 and 64
* Low Priority → Score < 35

This classification updates automatically unless manually overridden.

---

## USER ROLES

### USER

* Manage tasks
* View analytics
* Override priorities

### RULE MANAGER

* Configure prioritization rules
* Modify system behavior
* Control scoring logic

---

## USER INTERFACE DESIGN

The interface follows a **card-based layout** instead of traditional navigation panels.

* All actions are visible on the main screen
* Tasks are displayed as visual cards
* Color-coded indicators for priority levels
* Real-time score visualization
* Interactive charts and dashboards

The design focuses on clarity, readability, and quick decision-making.

---

## HOW TO RUN

Install required dependencies:

pip install streamlit plotly pandas numpy

Run the application:

streamlit run smart_sticky_notes.py

---

## AUTHENTICATION

* Register a new account from the login screen
* Choose role during registration (user or rule_manager)
* Login using created credentials
* Access features based on role permissions

---

## PROJECT HIGHLIGHTS

* Real-time dynamic prioritization
* Transparent scoring system
* Fully interactive UI with analytics
* No database dependency
* Role-based system control

---

## CONCLUSION

This project demonstrates how task management can be improved by introducing rule-based intelligence. Instead of static priority lists, tasks evolve dynamically based on real conditions.

The system combines automation, visualization, and user control into a single cohesive platform, making it more practical and closer to real-world decision-making.
