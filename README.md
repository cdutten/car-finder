# 🚗 AutoScout24 Car Finder

A Python-based web scraper for AutoScout24 that searches for cars based on your criteria and sends notifications with results. Perfect for running as a cron job or in a Kubernetes cluster.

## Features

- ✅ **Configurable Search**: Define multiple search criteria in CSV format
- 🔍 **Keyword Detection**: Search for specific features (e.g., "Harman Kardon", "Panoramic Roof")
- 📱 **Multiple Notification Channels**: Telegram, Slack, or Email
- 🎨 **Human-Readable Output**: Beautiful formatted messages with emojis
- ⚙️ **Kubernetes Ready**: Includes CronJob configuration
- 📊 **Results Storage**: Saves results as JSON for historical tracking

## Quick Start

### 1. Installation

```bash
# Clone or navigate to the project directory
cd car-finder

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

#### A. Set up search criteria

Edit `search_config.csv` with your desired car searches:

```csv
brand,model,price_min,price_max,fuel_type,doors
BMW,X5,20000,50000,Diesel,5
Audi,A6,15000,40000,Diesel,4
Mercedes-Benz,E-Class,25000,60000,Petrol,4
```

**Fields:**
- `brand`: Car manufacturer (required)
- `model`: Car model (optional)
- `price_min`: Minimum price in EUR (optional)
- `price_max`: Maximum price in EUR (optional)
- `fuel_type`: Fuel type - Petrol, Diesel, Electric, Hybrid, LPG, CNG (optional)
- `doors`: Number of doors - 2, 3, 4, 5 (optional)

#### B. Set up notifications

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and configure at least one notification method:

**Option 1: Telegram (Recommended - Easiest)**

1. Create a bot via [@BotFather](https://t.me/botfather) on Telegram
2. Get your chat ID by messaging [@userinfobot](https://t.me/userinfobot)
3. Add to `.env`:

```bash
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

**Option 2: Slack**

1. Create a Slack webhook: https://api.slack.com/messaging/webhooks
2. Add to `.env`:

```bash
SLACK_WEBHOOK_URL=your_slack_webhook_url_here
```

**Option 3: Email**

For Gmail, you need an [App Password](https://support.google.com/accounts/answer/185833):

```bash
EMAIL_FROM=your_email@gmail.com
EMAIL_TO=recipient@example.com
EMAIL_PASSWORD=your_app_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
```

#### C. Configure keywords

Edit the `SEARCH_KEYWORDS` in `.env`:

```bash
SEARCH_KEYWORDS=Harman Kardon,Panoramic Roof,LED Headlights,Leather Seats
```

### 3. Run Locally

```bash
python autoscout_scraper.py
```

Results will be:
- Printed to console
- Saved to `results/results_TIMESTAMP.json`
- Sent via your configured notification channel(s)

### 4. Test Notifications

```bash
python notifier.py
```

## Kubernetes Deployment

### Prerequisites

- Kubernetes cluster access
- `kubectl` configured
- Docker (for building custom image if needed)

### Deploy

1. **Create ConfigMap for search criteria:**

```bash
kubectl create configmap car-finder-config --from-file=search_config.csv
```

2. **Create Secret for credentials:**

```bash
kubectl create secret generic car-finder-secrets \
  --from-literal=TELEGRAM_BOT_TOKEN=your_token \
  --from-literal=TELEGRAM_CHAT_ID=your_chat_id \
  --from-literal=SEARCH_KEYWORDS="Harman Kardon,Panoramic Roof"
```

3. **Apply the CronJob:**

```bash
kubectl apply -f k8s/cronjob.yaml
```

4. **Verify deployment:**

```bash
# Check CronJob
kubectl get cronjob car-finder

# Check recent jobs
kubectl get jobs

# View logs
kubectl logs -l job-name=car-finder-<timestamp>
```

### Manual Trigger

To run the job immediately without waiting for the schedule:

```bash
kubectl create job --from=cronjob/car-finder car-finder-manual-$(date +%s)
```

## Project Structure

```
car-finder/
├── autoscout_scraper.py    # Main scraper logic
├── notifier.py              # Notification handlers
├── search_config.csv        # Search criteria configuration
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (create from .env.example)
├── .env.example            # Example environment configuration
├── README.md               # This file
├── k8s/
│   ├── cronjob.yaml        # Kubernetes CronJob definition
│   └── Dockerfile          # Docker image (optional)
└── results/                # Scraped results (auto-created)
    └── results_*.json      # Historical results
```

## Customization

### Change Schedule

Edit `k8s/cronjob.yaml` and modify the schedule (currently set to 18:00 CET daily):

```yaml
schedule: "0 16 * * *"  # 18:00 CET = 16:00 UTC (adjust for DST)
```

Cron format: `minute hour day month weekday`

### Add More Search Criteria

Simply add more rows to `search_config.csv`:

```csv
brand,model,price_min,price_max,fuel_type,doors
Porsche,911,50000,100000,Petrol,2
Tesla,Model 3,30000,50000,Electric,4
```

### Modify Scraping Logic

Edit `autoscout_scraper.py`:
- `build_search_url()`: Modify URL construction
- `_parse_listing()`: Change what data to extract
- `format_car_message()`: Customize message format

## Troubleshooting

### No cars found

- Check if the search criteria in `search_config.csv` are too restrictive
- Verify the AutoScout24 website structure hasn't changed
- Check logs: `cat scraper.log`

### Notifications not working

- Test notifications: `python notifier.py`
- Verify credentials in `.env`
- Check logs for error messages

### Kubernetes job failing

```bash
# Check pod logs
kubectl get pods
kubectl logs <pod-name>

# Check job status
kubectl describe job <job-name>

# Check secrets and configmaps
kubectl get secrets
kubectl get configmaps
```

### Rate limiting / Blocked by AutoScout24

- The scraper includes delays between requests
- Consider using a proxy or VPN if needed
- Don't run too frequently (once per day is recommended)

## Notes

- **Respect robots.txt**: This scraper is for personal use only
- **Rate limiting**: Built-in 2-second delay between requests
- **Data accuracy**: Scraped data depends on AutoScout24's HTML structure
- **Maintenance**: Website changes may require scraper updates

## License

This project is for educational and personal use only. Please respect AutoScout24's terms of service.

## Support

For issues or questions, please check:
1. The logs in `scraper.log`
2. Results in `results/` directory
3. Kubernetes pod logs if running in K8s

---

Happy car hunting! 🚗💨
