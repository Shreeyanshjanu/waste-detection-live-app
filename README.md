# ♻️ Smart Waste Detection System

A complete AI-powered smart waste management system that uses computer vision to identify waste types, reward users with points for recycling, and authenticate users via facial recognition — built with YOLOv8, FastAPI, and Flutter.

---

## 📽️ System Overview

```
User approaches tablet
        ↓
Front camera scans face automatically
        ↓
Known user → Home screen directly
New user   → Registration form (name + phone + selfie)
        ↓
User inserts waste into bin
        ↓
Camera captures waste image
        ↓
YOLOv8 model classifies waste type
        ↓
FastAPI awards points + saves to database
        ↓
User sees result + updated points on Flutter app
        ↓
14 seconds of inactivity → auto logout
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│              Flutter Mobile App                  │
│   Face Scan → Home → Scan Waste → History        │
└──────────────────────┬──────────────────────────┘
                       │ HTTP REST API
┌──────────────────────▼──────────────────────────┐
│              FastAPI Backend                     │
│   Auth │ Face Recognition │ Detection │ Rewards  │
│              SQLite Database                     │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│           YOLOv8 Classification Model            │
│     cardboard │ glass │ metal │ paper │ plastic  │
└─────────────────────────────────────────────────┘
```

---

## 🤖 Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| AI Model | YOLOv8n-cls (Ultralytics) | Waste classification |
| Face Auth | face_recognition (dlib) | Facial login |
| Backend | FastAPI + Python | REST API + business logic |
| Database | SQLite + SQLAlchemy | Data persistence |
| Frontend | Flutter (Dart) | Mobile app |
| Auth | JWT Tokens | Secure authentication |

---

## 📁 Project Structure

```
WasteDetection/
├── backend/
│   ├── models/
│   │   └── best.pt              ← trained YOLO model
│   ├── routers/
│   │   ├── auth.py              ← JWT token creation
│   │   ├── detect.py            ← waste detection endpoint
│   │   ├── face_auth.py         ← face login + registration
│   │   └── rewards.py           ← points + history endpoints
│   ├── config.json              ← waste class → points mapping
│   ├── database.py              ← SQLAlchemy models
│   ├── main.py                  ← FastAPI app entry point
│   └── requirements.txt
├── frontend/
│   └── lib/
│       ├── screens/
│       │   ├── face_scan_screen.dart
│       │   ├── face_register_screen.dart
│       │   ├── home_screen.dart
│       │   ├── scan_screen.dart
│       │   └── history_screen.dart
│       ├── services/
│       │   ├── api_service.dart
│       │   └── inactivity_timer.dart
│       ├── constants.dart
│       └── main.dart
├── research/
│   └── trials.ipynb             ← model training notebook
└── dataset/                     ← training data (not uploaded)
```

---

## 🗄️ Database Schema

### Users Table
| Column | Type | Description |
|---|---|---|
| id | Integer | Primary key |
| first_name | String | User's first name |
| last_name | String | User's last name |
| phone | String (unique) | Phone number |
| email | String | Optional email |
| face_encoding | Text | 128-point face vector |
| total_points | Integer | Accumulated reward points |
| is_verified | Boolean | Account verified status |
| created_at | DateTime | Registration timestamp |

### Waste Logs Table
| Column | Type | Description |
|---|---|---|
| id | Integer | Primary key |
| user_id | Integer | Foreign key → Users |
| waste_type | String | Detected waste class |
| confidence | Float | Model confidence score |
| points_earned | Integer | Points awarded |
| timestamp | DateTime | Scan timestamp |

---

## 🌐 API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/face/face-login` | None | Login via face scan |
| POST | `/face/register-face` | None | Register new user with face |
| POST | `/detect/` | JWT | Detect waste from image |
| GET | `/users/points` | JWT | Get total points |
| GET | `/users/history` | JWT | Get scan history |

---

## 🎯 Reward Points System

Points are configured in `config.json` — add new waste classes without changing any code:

```json
{
  "model_path": "models/best.pt",
  "default_points": 2,
  "waste_points": {
    "plastic"   : 10,
    "metal"     : 15,
    "glass"     : 12,
    "paper"     :  8,
    "cardboard" :  8
  }
}
```

---

## 🧠 Model Performance

Trained on 5-class waste dataset using YOLOv8 nano classification model via Google Colab with T4 GPU.

| Class | Test Images | Correct | Accuracy |
|---|---|---|---|
| Cardboard | 41 | 40 | 97.56% |
| Paper | 68 | 66 | 97.06% |
| Metal | 41 | 38 | 92.68% |
| Glass | 52 | 47 | 90.38% |
| Plastic | 37 | 31 | 83.78% |
| **Overall** | **239** | **222** | **92.89%** |

> Plastic scored lowest due to fewer training images (37 vs 68 for paper). More training data will improve this.

**Inference speed:** 5.9ms per image ✅

---

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.10+
- Flutter SDK
- Android device or emulator

### Backend Setup

```bash
# Clone the repository
git clone https://github.com/Shreeyanshjanu/waste-detection-yolov6-fastapi-flutter.git
cd WasteDetection/backend

# Install dependencies
pip install fastapi uvicorn python-multipart ultralytics pillow
pip install sqlalchemy python-jose passlib bcrypt
pip install face_recognition cmake dlib

# Add your trained model
# Place best.pt inside backend/models/

# Start the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
flutter pub get

# Update your laptop IP in lib/constants.dart
# static const String baseUrl = 'http://YOUR_IP:8000';

# Run the app
flutter run
```

---

## 📱 App Flow

### New User
```
App opens → Face scan screen
Front camera activates automatically
Face not recognized → Registration screen
Enter: First Name, Last Name, Phone Number
Take selfie → Account created → Home screen
```

### Returning User
```
App opens → Face scan screen
Front camera activates automatically
Face recognized → Home screen directly
```

### Waste Scanning
```
Tap "Scan Waste" → Camera opens
Take photo of waste item
Tap "Detect Waste"
Result shown: waste type + confidence + points earned
Points updated automatically
```

### Auto Logout
```
No interaction for 14 seconds on any screen
→ Automatically logged out
→ Returns to face scan screen
```

---

## 🔒 Security Features

- **Face Recognition** — 128-point facial encoding via dlib, threshold distance < 0.5
- **JWT Tokens** — 7-day expiry, signed with secret key
- **No Passwords** — face-only authentication, no password stored
- **CORS Protection** — configurable allowed origins
- **Inactivity Logout** — 14-second auto logout on all screens

---

## 🚀 Future Scope

### 1. 🌐 Cloud Deployment
Deploy FastAPI to a cloud server so the system works without a laptop:

```
Current:   Laptop runs FastAPI locally
Future:    Deploy to AWS / Google Cloud / Railway
Benefits:
→ No laptop needed inside the bin
→ Works from anywhere
→ Multiple bins can connect to one server
→ Real-time dashboard for administrators
```

**Recommended platforms:**
- Railway.app (free tier, easiest)
- Google Cloud Run (scalable)
- AWS EC2 (most control)

### 2. 📱 OTP Phone Verification
Add phone number verification during registration using SMS OTP:

```
User enters phone number during registration
        ↓
Backend generates 6-digit OTP
        ↓
OTP sent via Fast2SMS API (Indian, free tier)
        ↓
User enters OTP in app
        ↓
Phone verified → account activated
        ↓
Future: send reward notifications via SMS
```

**Why this matters:**
- Prevents fake registrations
- Enables SMS reward notifications
- Allows account recovery
- Required for production deployment

**Recommended service:** Fast2SMS (Indian numbers, free tier available)

---

## 🛠️ Development Notes

### Adding New Waste Classes
1. Retrain YOLO model with new class images
2. Replace `backend/models/best.pt`
3. Add new class to `config.json`:
```json
"waste_points": {
    "battery": 20
}
```
No other code changes needed ✅

### Changing Inactivity Timeout
In `lib/services/inactivity_timer.dart`:
```dart
static const int _timeoutSeconds = 14;  // change this value
```

### Changing Token Expiry
In `backend/routers/auth.py`:
```python
TOKEN_EXPIRE_HOURS = 168  # 7 days
```

---

## 👨‍💻 Author

**Shreeyansh**
- GitHub: [@Shreeyanshjanu](https://github.com/Shreeyanshjanu)
- Project: Smart Waste Management System
- Stack: YOLOv8 + FastAPI + Flutter + face_recognition

---

## 📄 License

This project is licensed under the MIT License.

---

> Built as a college project to encourage recycling through AI-powered waste detection and a gamified reward points system.
