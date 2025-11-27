# 🎓 Esprit Grades Monitor - Docker Setup

Monitor your ESPRIT grades automatically and receive beautiful email notifications!

## 📋 Prerequisites

- Docker installed ([Get Docker](https://docs.docker.com/get-docker/))
- Docker Compose installed (usually comes with Docker Desktop)
- Gmail account with App Password ([How to create](https://support.google.com/accounts/answer/185833))

## 🚀 Quick Start

### Option 1: Using Pre-built Image (Recommended)

1. **Download the docker-compose.yml file**

2. **Create your `.env` file** in the same directory:
   ```bash
   cp .env.example .env
   nano .env  # or use any text editor
   ```

3. **Fill in your credentials** in `.env`:
   ```env
   STUDENT_ID=your_student_id
   PASSWORD=your_password
   EMAIL_SENDER=your_email@gmail.com
   EMAIL_PASSWORD=your_gmail_app_password
   EMAIL_RECEIVER=notification_email@gmail.com
   CHECK_INTERVAL_SECONDS=30
   ```

4. **Run the container**:
   ```bash
   docker-compose up -d
   ```

### Option 2: Building from Source

1. **Clone or download all files** to a directory

2. **Build the Docker image**:
   ```bash
   docker build -t esprit-grades-monitor:latest .
   ```

3. **Create your `.env` file** (same as Option 1)

4. **Run the container**:
   ```bash
   docker-compose up -d
   ```

## 📊 Managing the Container

### View logs (real-time):
```bash
docker-compose logs -f
```

### Stop the monitor:
```bash
docker-compose down
```

### Restart the monitor:
```bash
docker-compose restart
```

### Check status:
```bash
docker-compose ps
```

### View last 50 log lines:
```bash
docker-compose logs --tail=50
```

## 📁 File Structure

```
your-project-folder/
├── docker-compose.yml
├── .env                    # Your credentials (keep private!)
├── .env.example           # Template for .env
├── Dockerfile             # Docker build instructions
├── esprit_monitor.py      # Main script
├── requirements.txt       # Python dependencies
└── data/                  # Auto-created for grades_data.json
    └── grades_data.json   # Stored grades history
```

## ⚙️ Configuration

Edit `.env` to customize:

| Variable | Description | Default |
|----------|-------------|---------|
| `STUDENT_ID` | Your ESPRIT student ID | Required |
| `PASSWORD` | Your ESPRIT password | Required |
| `EMAIL_SENDER` | Gmail address to send from | Required |
| `EMAIL_PASSWORD` | Gmail App Password | Required |
| `EMAIL_RECEIVER` | Email to receive notifications | Required |
| `CHECK_INTERVAL_SECONDS` | Check frequency | 30 |
| `TIMEOUT_SECONDS` | Browser timeout | 60 |
| `MAX_RETRIES` | Retry attempts on failure | 3 |

## 🔐 Gmail App Password Setup

1. Go to your Google Account settings
2. Navigate to Security → 2-Step Verification
3. Scroll down to "App passwords"
4. Generate a new app password for "Mail"
5. Copy the 16-character password to your `.env` file

**Note**: You need 2-Factor Authentication enabled to create App Passwords.

## 🐛 Troubleshooting

### Container keeps restarting:
```bash
docker-compose logs
```
Check for credential errors or network issues.

### No emails received:
- Verify Gmail App Password is correct
- Check spam folder
- Ensure 2FA is enabled on Gmail
- Verify `EMAIL_SENDER` and `EMAIL_PASSWORD` in `.env`

### "Permission denied" errors:
```bash
chmod +x esprit_monitor.py
```

### Clear data and start fresh:
```bash
docker-compose down
rm -rf data/
docker-compose up -d
```

## 🔄 Updating

### Update to latest version:
```bash
docker-compose down
docker pull esprit-grades-monitor:latest  # If using pre-built
# OR
docker build -t esprit-grades-monitor:latest .  # If building from source
docker-compose up -d
```

## 🛑 Stopping Permanently

```bash
docker-compose down
# Optional: remove data
rm -rf data/
```

## 📝 Notes

- The container runs in the background continuously
- First run sends all current grades
- Subsequent checks notify only NEW grades
- Data persists in `./data/grades_data.json`
- Logs are accessible via `docker-compose logs`
- Container auto-restarts if it crashes

## 🆘 Support

If you encounter issues:
1. Check logs: `docker-compose logs -f`
2. Verify `.env` configuration
3. Ensure Docker is running
4. Check internet connectivity

## 📜 License

MIT License - Feel free to modify and distribute!

---

**Happy grade monitoring! 🎓📧**