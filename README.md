# ♟️ CaissaMinds

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-007ACC?style=for-the-badge&logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)

*Your personal, AI-powered chess coach that understands how your mind works.*

## WHAT IS CAISSAMINDS

CaissaMinds is a personal chess coaching application designed to democratize elite chess training. It doesn't just evaluate moves as "good" or "bad"—it analyses your play style to figure out *why* your brain made them. By identifying your unique cognitive blind spots and assigning you a player archetype, it crafts a personalized training plan previously only accessible to those paying for expensive human coaches.

Unlike Chess.com or Lichess which offer standard engine analysis, or Aimchess which offers basic statistics, CaissaMinds integrates cutting-edge features like eye tracking to see where your focus wanders under time pressure, and MediaPipe-based face analysis to measure stress levels. It even provides an AI sparring bot tailored to your playstyle, along with an integrated network security monitoring module to ensure safe play.

## CURRENT BUILD STATUS

| Phase | What | Status |
|---|---|---|
| Phase 1 | HTML + Tailwind CSS (Static Frontend) | ✅ Complete |
| Phase 2 | TypeScript (Interactive Frontend) | ✅ Complete |
| Phase 3 | Core Backend (FastAPI, DB Models, Auth) | 🔄 In Progress |
| Phase 4–12 | Security, Cloud, Voice, Advanced AI | 🔒 Planned |

## FEATURES

### LIVE
- **Static & Interactive UI:** Fully styled responsive frontend with Tailwind CSS and interactive Chessground boards.
- **WebSocket & Stream Management:** Real-time game WebSocket client and adaptive stream manager for seamless connection.
- **Face & Eye Tracking Setup:** WebGazer integration for eye tracking and MediaPipe for stress/focus analysis.
- **Core Backend Architecture:** FastAPI setup, PostgreSQL/MongoDB schemas, and authentication models.

### IN DEVELOPMENT / PLANNED
- **Gemini AI Coaching Pipeline:** Multi-agent RAG for post-game reviews and archetype coaching.
- **Cognitive Blind Spot Profiling:** Generating targeted puzzles from personal weaknesses.
- **PyShark Security Module:** Real-time Docker network traffic monitoring against brute force and replay attacks.
- **Voice & Telegram Integrations:** Play via Telegram bot or voice commands (in blindfold mode).
- **AWS Migration:** Full scale out using ECS Fargate, MSK, and RDS.

## CHAMPION COACH SYSTEM

The heart of CaissaMinds is the archetype-aware coaching system. After a brief onboarding quiz and analysis of your first 20 games, the system assigns you one of the following archetypes, matching you with a tailored AI Champion Coach whose play style matches yours:

| Archetype | Description |
|-----------|-------------|
| 🗡️ **Attacker** | Creates imbalances, sacrifices for initiative, prefers sharp positions |
| 🏰 **Positional** | Accumulates small advantages, avoids unnecessary complications |
| ⚡ **Tactical** | Pattern recognition specialist, seeks combinational opportunities |
| 🎯 **Universal** | Adapts to position demands, no strong bias |
| 🏁 **Endgame Specialist** | Converts small edges, exceptional technique |

Each coach provides feedback in their distinct persona—an Attacker coach will recommend active piece play, while a Positional coach will focus on consolidating advantages.

## SECURITY MODULE

To satisfy Information Security Learning (ISL) requirements, CaissaMinds runs a dedicated background PyShark listener on the Docker network interface. This module detects:
- **WebSocket Replay Attacks** via packet timing analysis.
- **Brute Force Attempts** by monitoring request rates on auth endpoints.
- **Nmap-style Port Scans** through packet pattern matching.

A completely isolated Admin Panel (running on a separate port) provides a live log stream, IP whitelisting, and Google Authenticator 2FA to manage security events.

## TECH STACK

| Category | Technology |
|---|---|
| **Frontend** | HTML, Tailwind CSS, TypeScript, Chessground, WebGazer.js, MediaPipe |
| **Backend** | Python, FastAPI, pyotp, passlib |
| **Chess Engines** | Stockfish, Maia, LCZero (via adapter), Syzygy |
| **LLM/AI** | Google Gemini (Multi-Agent RAG), TensorFlow.js |
| **Database** | PostgreSQL (with pgvector), MongoDB, Redis |
| **Security** | PyShark, Scapy, PyJWT |
| **Infrastructure** | Docker, Kafka, AWS (S3, ECS Fargate, RDS, MSK) |

## ARCHITECTURE DIAGRAM

```text
┌──────────────────────────────────────────────────────────────────┐
│                      FRONTEND (Port 3000)                         │
│              HTML + Tailwind CSS + TypeScript                     │
│                                                                   │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────────┐  │
│  │ Chessground │  │ WebGazer /   │  │  MediaPipe Face Mesh   │  │
│  │ board lib   │  │ Tobii SDK    │  │  + TensorFlow.js       │  │
│  └─────────────┘  └──────────────┘  │  (runs 100% locally)   │  │
│                                      └────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────┐   │
│  │            ADAPTIVE STREAM MANAGER (TypeScript)            │   │
│  │  Priority 1: Chess WebSocket (never dropped)               │   │
│  │  Priority 2: Face analysis frames (degrades 30→5fps→off)  │   │
│  │  Priority 3: WebRTC voice (degrades bitrate → mute+notify)│   │
│  └───────────────────────────────────────────────────────────┘   │
└─────────────────────────┬────────────────────────────────────────┘
                          │ HTTP / WebSocket / WebRTC signalling
┌─────────────────────────▼────────────────────────────────────────┐
│                   MAIN BACKEND (Port 8000)                        │
│                       FastAPI (Python)                            │
│                                                                   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │  Chess   │ │  Auth    │ │  Room    │ │  Telegram Bot    │   │
│  │  Router  │ │  Router  │ │  Router  │ │  Webhook Router  │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │              Gemini Multi-Agent Layer                     │    │
│  │   Agent 1: Game Parser                                    │    │
│  │   Agent 2: Cognitive Analyser (+ face score integration)  │    │
│  │   Agent 3: Archetype Coach                                │    │
│  │   Agent 4: Face + Gaze Insight Synthesiser                │    │
│  └──────────────────────────────────────────────────────────┘    │
└──────┬──────────────┬──────────────────┬─────────────────────────┘
       │              │                  │
┌──────▼──┐    ┌──────▼──┐    ┌─────────▼──┐    ┌───────────────┐
│  Redis  │    │  Kafka  │    │  Stockfish  │    │ Telegram API  │
│ (cache) │    │(async Q)│    │  (engine)   │    │ (external)    │
└─────────┘    └─────┬───┘    └────────────┘    └───────────────┘
                     │
┌────────────────────▼────────────────────────────────────────────┐
│                      DATABASE LAYER                              │
│   PostgreSQL + pgvector       │   MongoDB                        │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│                  SECURITY MODULE (Background)                     │
│            PyShark listener on Docker network                     │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│              ADMIN PANEL (Port 9000 — ISOLATED)                   │
│              Separate FastAPI app with IP whitelist + 2FA         │
└──────────────────────────────────────────────────────────────────┘
```

## GETTING STARTED

**Prerequisites:**
- Docker & Docker Compose
- Git
- API Keys (Gemini, Lichess, Telegram — see `.env.example`)

**Installation:**
```bash
git clone https://github.com/yourusername/caissaminds.git
cd caissaminds
cp .env.example .env
# Fill in your .env values
docker compose up --build
```
That's it — one command to start the entire stack.

## PROJECT STRUCTURE

```text
caissaminds/
├── admin/            # Isolated Admin Panel (Port 9000)
├── aws/              # Terraform configurations
├── backend/          # FastAPI Python backend (Port 8000)
├── data/             # PGN seeds and RAG knowledge base
├── docs/             # Architecture Decision Records (ADRs)
├── frontend/         # HTML/Tailwind & TypeScript frontend (Port 3000)
├── k8s/              # Kubernetes deployment manifests
├── security/         # PyShark monitoring module
├── simulation/       # Load testing and bot simulations
└── tests/            # Pytest and component test suites
```

## DEVELOPMENT PHASES

| Phase | Description |
|---|---|
| Phase 1 | HTML + Tailwind CSS (Static Frontend) |
| Phase 2 | TypeScript (Interactive Frontend) |
| Phase 3 | Python Backend (FastAPI, DB schemas) |
| Phase 4 | Chess Engine Integrations (Stockfish, Maia, LCZero) |
| Phase 5 | Gemini AI Coaching Agents & Archetype System |
| Phase 6 | Multimodal RAG & Champion Persona Engine |
| Phase 7 | Communication (WebRTC, Telegram Bot, Voice) |
| Phase 8 | Face & Eye Tracking + Adaptive Stream Manager |
| Phase 9 | Security Module (PyShark, Auth Monitoring, Admin Panel) |
| Phase 10 | Dockerization & Local Orchestration |
| Phase 11 | Kubernetes Migration & Load Testing Simulation |
| Phase 12 | AWS Deployment & Terraform Automation |

## FOR EVALUATORS / HR
**What This Project Demonstrates:**
- **Full-Stack Proficiency:** Bridging interactive TypeScript frontends with asynchronous Python microservices.
- **AI Engineering:** Designing complex multi-agent RAG pipelines with LLMs like Google Gemini.
- **Security First:** Implementing robust defense-in-depth with packet-level monitoring, 2FA, and isolated admin layers.
- **Cloud Architecture:** Scaling a containerized application via Docker, Kubernetes, and AWS Terraform.
- **Domain Expertise:** Utilizing chess-specific libraries (Chessground, Stockfish) to solve deep, context-aware problems.
- **Real-Time Data Handling:** Managing WebSockets, WebRTC, and dynamic stream degradation gracefully under load.

## ISL SECURITY COMPLIANCE

| ISL Topic | Implementation |
|---|---|
| **Access Control** | `backend/routers/auth.py` (JWT auth), `admin/auth.py` (IP Whitelist + 2FA) |
| **Network Security** | `security/monitor.py` (PyShark listener), `security/anomaly/port_scan_detector.py` |
| **Application Security** | `security/anomaly/brute_force_detector.py`, `security/anomaly/replay_attack_detector.py` |
| **Data Protection** | `backend/services/auth_service.py` (bcrypt hashing, secure cookie handling) |

## CONTRIBUTING

This is an academic project. Not open for external contributions.

## LICENSE

MIT
