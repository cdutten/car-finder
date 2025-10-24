# 🚀 Quick Start Guide

## Local Setup (5 minutes)

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure notifications
```bash
cp .env.example .env
# Edit .env with your Telegram bot credentials
```

**Get Telegram Bot Token:**
1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` and follow instructions
3. Copy the token you receive
4. Search for [@userinfobot](https://t.me/userinfobot) and send `/start` to get your chat ID

### 3. Edit search criteria
Edit `search_config.csv`:
```csv
brand,model,price_min,price_max,fuel_type,doors
BMW,X5,20000,50000,Diesel,5
```

### 4. Run it!
```bash
python autoscout_scraper.py
```

You should receive a Telegram message with car listings! 🎉

---

## Kubernetes Setup (10 minutes)

### Prerequisites
- Kubernetes cluster running
- `kubectl` configured
- `.env` file configured (see above)

### Deploy
```bash
cd k8s
./deploy.sh
```

### Verify
```bash
kubectl get cronjob car-finder
kubectl get pods
```

### Test immediately
```bash
kubectl create job --from=cronjob/car-finder car-finder-test-$(date +%s)
kubectl logs -l app=car-finder --follow
```

### Remove
```bash
cd k8s
./undeploy.sh
```

---

## Customization

### Change schedule
Edit `k8s/cronjob.yaml`:
```yaml
schedule: "0 16 * * *"  # Daily at 18:00 CET
```

### Add more searches
Add rows to `search_config.csv`:
```csv
brand,model,price_min,price_max,fuel_type,doors
Porsche,911,50000,100000,Petrol,2
Tesla,Model 3,30000,50000,Electric,4
```

### Change keywords
Edit `.env`:
```bash
SEARCH_KEYWORDS=Harman Kardon,Panoramic Roof,LED Headlights
```

---

## Troubleshooting

**No notifications?**
```bash
python notifier.py  # Test notifications
```

**No cars found?**
- Check if search criteria are too restrictive
- View logs: `cat scraper.log`

**Kubernetes issues?**
```bash
kubectl describe cronjob car-finder
kubectl logs -l app=car-finder
```

---

Happy car hunting! 🚗💨
