# 🏃‍♂️ Badger Running Dashboard

A serverless running dashboard that displays your Garmin Connect running statistics on a Pimoroni Badger2040W e-ink display. Built with AWS Lambda, Python, and MicroPython for ultra-low power consumption and months of battery life.

![Badger2040W Running Dashboard](https://img.shields.io/badge/Platform-Badger2040W-green) ![AWS Lambda](https://img.shields.io/badge/AWS-Lambda-orange) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![MicroPython](https://img.shields.io/badge/MicroPython-Compatible-lightblue)

## 📱 What It Does

This project transforms a tiny e-ink display into a always-visible running dashboard that shows:

- **Current Week Progress**: Your running distance vs weekly target
- **6-Week Chart**: Visual bar chart of your recent running history
- **Training Metrics**: Target distance, long run recommendations, reduced weeks
- **German Time Format**: Last update time in "Mo 14" format (Monday 2 PM)
- **Ultra-Low Power**: Months of battery life with automatic hourly updates

## 🏗️ Architecture

### Serverless AWS Backend

```
Garmin Connect API → Lambda Fetcher (4hr schedule) → Private S3 → API Lambda → Badger Device
```

- **Garmin Fetcher Lambda**: Authenticates with Garmin Connect, processes running data, uploads to S3
- **API Lambda**: Serves JSON data via Function URL with simple API key authentication
- **Private S3 Bucket**: Secure storage for running data JSON
- **EventBridge Schedule**: Automatic data fetching every 4 hours

### Ultra-Low Power Firmware

- **Direct Boot**: No home screen - boots straight to running stats
- **Power Optimization**: Uses Badger2040W's native `halt()` mode (~10µA consumption)
- **Smart Wake**: Hourly automatic updates + instant button wake
- **German Localization**: Day names and 24-hour time format

## 🚀 Quick Start

### Prerequisites

- [AWS CLI](https://aws.amazon.com/cli/) configured
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) installed
- Garmin Connect account
- Pimoroni Badger2040W device

### 1. Deploy AWS Infrastructure

```bash
# Clone the repository
git clone https://github.com/yourusername/badger-running-dashboard.git
cd badger-running-dashboard

# Set your Garmin credentials
export GARMIN_EMAIL='your-email@example.com'
export GARMIN_PASSWORD='your-garmin-password'
export GARMIN_API_KEY='your-secret-api-key'

# Deploy the serverless backend
bash scripts/deploy.sh
```

The deployment will output your API URL - copy this for the firmware configuration.

### 2. Configure Firmware

Update `firmware/WIFI_CONFIG.py` with your settings:

```python
# WiFi Configuration
SSID = "your-wifi-network"
PSK = "your-wifi-password"

# API Configuration (from deployment output)
GARMIN_API_URL = "https://your-lambda-url.lambda-url.eu-central-1.on.aws/"
GARMIN_API_KEY = "your-secret-api-key"  # Same as above
```

### 3. Flash to Badger2040W

1. Connect your Badger2040W via USB
2. Copy all files from `firmware/` to the device
3. Reset the device - it will boot directly to your running dashboard!

## 📊 Features

### Smart Training Metrics

- **10% Rule Implementation**: Automatic weekly distance increase recommendations
- **Reduced Week Detection**: Identifies recovery weeks in your training plan
- **Long Run Suggestions**: Calculates recommended long run distance (33% of weekly target)
- **Progress Tracking**: Visual progress bar for weekly goals

### Power Efficiency

- **Ultra-Low Power**: ~10µA in sleep mode (99.95% power reduction)
- **Smart Scheduling**: Only wakes for hourly updates or button presses
- **Battery Life**: 3-6 months on a single charge
- **Instant Wake**: Any button press immediately shows fresh data

### User Experience

- **No Navigation**: Single-purpose device focused on running stats
- **German Time**: Localized day names (Mo, Di, Mi, Do, Fr, Sa, So)
- **Visual Charts**: 6-week running distance bar chart
- **One-Button Refresh**: Press C to manually update data

## 🛠️ Technical Details

### AWS Components

| Component                 | Purpose                          | Configuration                         |
| ------------------------- | -------------------------------- | ------------------------------------- |
| **Garmin Fetcher Lambda** | Fetches data from Garmin Connect | Python 3.12, 256MB RAM, 3min timeout  |
| **API Lambda**            | Serves data with API key auth    | Python 3.12, 128MB RAM, 30sec timeout |
| **S3 Bucket**             | Private data storage             | Block all public access               |
| **EventBridge Rule**      | Scheduled data fetching          | Every 4 hours                         |
| **Function URL**          | Public API endpoint              | CORS enabled, no AWS auth             |

### Firmware Architecture

```
main.py              # Power-optimized main loop
├── data_fetcher.py  # HTTP client for Lambda API
├── apps/
│   └── running_app.py    # Running statistics display
├── core/
│   ├── app_manager.py    # Single app management
│   ├── button_handler.py # Button input handling
│   └── base_app.py      # App base class
└── config.py        # Device configuration
```

### Data Flow

1. **Garmin Fetcher Lambda** (every 4 hours):

   - Authenticates with Garmin Connect
   - Fetches last 6 weeks of running activities
   - Applies 10% rule for training recommendations
   - Saves JSON to private S3 bucket

2. **API Lambda** (on request):

   - Validates API key from request header
   - Reads latest data from S3
   - Returns JSON with CORS headers

3. **Badger Firmware** (hourly + on button press):
   - Wakes from ultra-low power mode
   - Fetches data from API Lambda
   - Renders German-localized display
   - Returns to sleep mode

## 🔧 Customization

### Modify Training Rules

Edit `cloud/functions/garmin-fetcher/tenpercentrule.py` to customize:

- Weekly distance increase percentage
- Recovery week frequency
- Long run percentage of weekly volume

### Change Display Layout

Edit `firmware/apps/running_app.py` to customize:

- Chart dimensions and styling
- Text positioning and formatting
- Progress bar appearance
- German day names (or switch to English)

### Adjust Power Management

Edit `firmware/main.py` to modify:

- Update frequency (default: 1 hour)
- Sleep timeout before entering halt mode
- Button wake behavior

## 💡 Why This Project?

As an active runner and serverless enthusiast, I wanted a simple, always-visible way to track my training progress without reaching for my phone. The Badger2040W's e-ink display is perfect for this - readable in any light, ultra-low power consumption, and satisfying to use.

The serverless AWS backend keeps costs minimal (essentially free for personal use) while providing reliable data fetching and processing. The entire system runs for months unattended, automatically keeping my running stats current.

## 📈 Cost Estimation

**AWS Costs** (monthly, personal use):

- Lambda invocations: ~$0.01
- S3 storage: ~$0.01
- Data transfer: ~$0.01
- **Total: ~$0.03/month** ☕

**Battery Life**:

- Typical usage: **3-6 months** per charge
- Heavy usage (frequent button presses): **1-2 months**

## 🤝 Contributing

Contributions welcome! Some ideas:

- **Multi-sport support**: Cycling, swimming, etc.
- **Weather integration**: Show conditions for next run
- **Race countdown**: Days until next race
- **Heart rate zones**: Training intensity recommendations
- **Social features**: Compare with friends (via Strava API)

## 📄 License

MIT License - feel free to use this project for your own running dashboard!

## 🏃‍♂️ About

Built by a runner who loves serverless architecture and tiny displays. Follow my running journey and other projects on GitHub!

---

_Keep running, keep building! 🏃‍♂️💨_
