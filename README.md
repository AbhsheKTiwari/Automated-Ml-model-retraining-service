# 🤖 Automated ML Model Retraining Service

An automated service that monitors ML model performance and triggers retraining when accuracy drops below a threshold.

---

## 📋 Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| API Server | **FastAPI** | REST API endpoints |
| Task Queue | **Celery** | Background task processing |
| Message Broker | **RabbitMQ** | Message queue between API and Worker |
| ML Framework | **scikit-learn** | Iris dataset classifier |
| Scheduler | **Celery Beat** | Periodic performance monitoring |

---

## 🔧 INSTALLATION (One-Time Setup)

### Step 1: Install Erlang (Required for RabbitMQ)

**Download URL:**
```
https://github.com/erlang/otp/releases/download/OTP-26.2.1/otp_win64_26.2.1.exe
```

1. Download the file
2. Run the installer
3. Click Next → Next → Next → Finish

### Step 2: Install RabbitMQ

**Download URL:**
```
https://github.com/rabbitmq/rabbitmq-server/releases/download/v3.13.0/rabbitmq-server-3.13.0.exe
```

1. Download the file
2. Run the installer
3. Click Next → Next → Next → Finish
4. RabbitMQ will start automatically as a Windows service

### Step 3: Install Python Dependencies

Open PowerShell and run:
```powershell
cd d:\Personal\Projects_Computer_Science_And_Engineering\abhishek\Model_Retraining
pip install -r requirements.txt
```

**Requirements (requirements.txt):**
```
fastapi>=0.109.0
uvicorn>=0.27.0
celery>=5.3.0
scikit-learn>=1.3.0
joblib>=1.3.2
pydantic>=2.5.0
```

---

## 🚀 HOW TO RUN (Need 3 Terminals)

### Terminal 1: Celery Worker (Processes Tasks)

```powershell
cd d:\Personal\Projects_Computer_Science_And_Engineering\abhishek\Model_Retraining
python run_worker.py
```

**You will see:**
```
============================================================
        Celery Worker - Task Processor
============================================================
celery@YOUR-PC ready.
```

### Terminal 2: Celery Beat (Scheduler - Every 30 Seconds)

```powershell
cd d:\Personal\Projects_Computer_Science_And_Engineering\abhishek\Model_Retraining
python run_beat.py
```

**You will see:**
```
============================================================
        Celery Beat - Task Scheduler
============================================================
celery beat v5.6.2 is starting.
beat: Starting...
```

### Terminal 3: FastAPI Server (API)

```powershell
cd d:\Personal\Projects_Computer_Science_And_Engineering\abhishek\Model_Retraining
python run_api.py
```

**You will see:**
```
============================================================
        ML Model Retraining Service - API Server
============================================================
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### ✅ Now Open Browser:
```
http://localhost:8000/docs
```

---

## 🧪 HOW TO TEST

### 1. Train the Model First
```powershell
Invoke-RestMethod http://localhost:8000/train -Method POST
```

**Response:**
```json
{
    "status": "success",
    "test_accuracy": 0.9667,
    "training_samples": 120
}
```

### 2. Make a Prediction
```powershell
$body = '{"features": [5.1, 3.5, 1.4, 0.2]}'
Invoke-RestMethod http://localhost:8000/predict -Method POST -Body $body -ContentType "application/json"
```

**Response:**
```json
{
    "class_name": "setosa",
    "confidence": 0.98
}
```

### 3. Simulate Bad Performance (Triggers Retraining)
```powershell
Invoke-RestMethod "http://localhost:8000/simulate-drift?drift_percentage=0.6" -Method POST
```

**Response:**
```json
{
    "simulated_samples": 15,
    "wrong_added": 9,
    "message": "Added 15 simulated predictions (9 incorrect). Performance check triggered!"
}
```

### 4. Check Metrics
```powershell
Invoke-RestMethod http://localhost:8000/metrics
```

---

## 🔄 HOW AUTO-RETRAINING WORKS (Simple Explanation)

### The Flow in Simple Words:

```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│   1. YOU train the model first (POST /train)                │
│                        ↓                                    │
│   2. Model is ready! Accuracy = 97%                         │
│                        ↓                                    │
│   3. YOU make predictions (POST /predict)                   │
│                        ↓                                    │
│   4. Every 30 seconds, CELERY BEAT asks:                    │
│      "Hey! Is the model still good?"                        │
│                        ↓                                    │
│   5. System checks: How many predictions were correct?      │
│      - If 80% or more correct → Model is HEALTHY ✅         │
│      - If less than 80% correct → Model is BAD ❌           │
│                        ↓                                    │
│   6. If model is BAD:                                       │
│      - Celery Beat sends message to RabbitMQ:               │
│        "Please retrain the model!"                          │
│                        ↓                                    │
│   7. CELERY WORKER receives the message and:                │
│      - Retrains the model with fresh data                   │
│      - Saves the new model                                  │
│      - Resets the accuracy counter                          │
│                        ↓                                    │
│   8. Model is good again! Back to step 3.                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### When Does Retraining Happen?

| Condition | Action |
|-----------|--------|
| Accuracy >= 80% | ✅ Model is healthy, do nothing |
| Accuracy < 80% | ❌ Trigger automatic retraining |

### What Triggers Accuracy Drop?

In real world:
- Model becomes outdated
- Data distribution changes
- New types of data appear

For testing (this project):
- Use `/simulate-drift` endpoint
- It adds fake wrong predictions
- This makes accuracy drop below 80%
- Then retraining is triggered automatically!

---

## 📊 ALL API ENDPOINTS

| Endpoint | Method | What It Does |
|----------|--------|--------------|
| `/` | GET | Welcome message |
| `/status` | GET | Check if everything is running |
| `/train` | POST | Train the model (do this first!) |
| `/predict` | POST | Make a prediction |
| `/predict-and-record` | POST | Predict and record for monitoring |
| `/retrain` | POST | Manually trigger retraining |
| `/metrics` | GET | See current accuracy |
| `/simulate-drift` | POST | Simulate bad predictions (for testing) |
| `/task/{task_id}` | GET | Check status of a Celery task |
| `/reset-monitor` | POST | Reset all metrics |

---

## 🏗️ PROJECT STRUCTURE

```
Model_Retraining/
│
├── app/
│   ├── __init__.py
│   ├── main.py              ← FastAPI application (all endpoints)
│   ├── config.py            ← Settings (RabbitMQ URL, thresholds)
│   ├── celery_app.py        ← Celery configuration
│   │
│   ├── model/
│   │   ├── trainer.py       ← Trains the model
│   │   └── predictor.py     ← Makes predictions
│   │
│   └── tasks/
│       └── celery_tasks.py  ← Celery task definitions
│
├── models/
│   └── iris_classifier.joblib   ← Saved trained model
│
├── requirements.txt         ← Python packages needed
├── run_api.py               ← Start FastAPI (Terminal 3)
├── run_worker.py            ← Start Celery Worker (Terminal 1)
├── run_beat.py              ← Start Celery Beat (Terminal 2)
└── README.md                ← This file
```

---

## 🔌 WHAT EACH COMPONENT DOES

### 1. RabbitMQ (Message Broker)
- Acts like a "post office"
- Receives messages (tasks) from FastAPI
- Delivers messages to Celery Worker
- Runs as Windows service in background

### 2. Celery Worker (Task Processor)
- Like a "factory worker"
- Waits for tasks from RabbitMQ
- When task arrives, it processes it
- For retraining: loads data, trains model, saves it

### 3. Celery Beat (Scheduler)
- Like an "alarm clock"
- Every 30 seconds, it says: "Time to check performance!"
- Sends a task to RabbitMQ
- RabbitMQ delivers it to Celery Worker

### 4. FastAPI (API Server)
- The "front door"
- You talk to this via HTTP requests
- It can train models, make predictions
- It can send tasks to RabbitMQ

---

## ❓ TROUBLESHOOTING

### RabbitMQ not working?
```powershell
# Check if RabbitMQ service is running
Get-Service -Name "RabbitMQ"

# Check if port 5672 is open
netstat -an | findstr "5672"
```

### Celery Worker not connecting?
- Make sure RabbitMQ is running first
- Check the error messages in the terminal

### Need to restart everything?
1. Press Ctrl+C in all terminals
2. Start again in order: Worker → Beat → API

---

## 📝 QUICK REFERENCE

### Start Everything (3 Terminals):

```powershell
# Terminal 1
python run_worker.py

# Terminal 2
python run_beat.py

# Terminal 3
python run_api.py
```

### Test Commands:

```powershell
# Train model
Invoke-RestMethod http://localhost:8000/train -Method POST

# Make prediction
$body = '{"features": [5.1, 3.5, 1.4, 0.2]}'
Invoke-RestMethod http://localhost:8000/predict -Method POST -Body $body -ContentType "application/json"

# Simulate drift (triggers retraining)
Invoke-RestMethod "http://localhost:8000/simulate-drift?drift_percentage=0.6" -Method POST

# Check metrics
Invoke-RestMethod http://localhost:8000/metrics
```

---

## ✅ DELIVERABLES CHECKLIST

- [x] **FastAPI** - REST API server
- [x] **Celery** - Task queue for background processing
- [x] **RabbitMQ** - Message broker
- [x] **scikit-learn** - ML model (Iris classifier)
- [x] **Performance Monitor** - Checks accuracy every 30 seconds
- [x] **Auto-Retraining** - Triggers when accuracy < 80%
- [x] **Celery Beat** - Scheduler for periodic checks
- [x] **run_worker.py** - Script to run Celery worker
- [x] **run_beat.py** - Script to run scheduler
- [x] **README.md** - Complete documentation

---

## 👨‍💻 AUTHOR

Built as per requirements:
- Python 3
- FastAPI
- Celery
- RabbitMQ
- scikit-learn
