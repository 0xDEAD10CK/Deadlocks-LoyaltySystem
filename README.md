# NFC Loyalty Program System

A WIP loyalty program application using NFC cards for customer identification and transaction management.

## Features

- **NFC Card Reading**: Uses PySCard (PC/SC) for reliable NFC card detection
- **Customer Management**: Register new customers and manage existing ones
- **Points System**: Earn points on purchases with configurable rewards
- **Transaction History**: Track all customer transactions
- **Auto-Population**: New customer registration auto-populates detected card IDs
- **SQLite Database**: Reliable local data storage

## Requirements

- Python 3.7+
- PySCard library for NFC functionality
- ACR122U NFC Reader (or compatible PC/SC reader)
- Windows with Smart Card services

## Installation

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Connect ACR122U NFC Reader:**
   - Plug in the ACR122U via USB
   - Ensure Smart Card services are running on Windows
   - No additional drivers needed (uses Windows PC/SC)

## Usage

### Running the Application

**Option 1: Using the batch file (Recommended)**
```bash
run_loyalty_program.bat
```

**Option 2: Direct Python execution**
```bash
python main.py
```

### Application Features

1. **Customer Registration**
   - Click "Register New Customer"
   - Place NFC card on reader (auto-populates Card ID)
   - Fill in customer details
   - Customer receives welcome bonus points

2. **Customer Transactions**
   - Place customer's NFC card on reader
   - System automatically detects and loads customer
   - Enter purchase amount
   - Points are automatically calculated and added

3. **Customer Management**
   - View customer details and transaction history
   - Search customers by name or card ID
   - Edit customer information

## File Structure

```
LoyaltySystem/
├── main.py                 # Main GUI application
├── nfc_manager.py          # PySCard NFC management
├── customer_database.py    # SQLite database operations
├── loyalty_manager.py      # Business logic and rewards
├── dialogs.py             # GUI dialog windows
├── config.ini             # Application configuration
├── requirements.txt       # Python dependencies
├── run_loyalty_program.bat # Windows launcher
└── loyalty_customers.db   # SQLite database (created automatically)
```

## Configuration

Edit `config.ini` to customize:

- **Points System**: Points per dollar, bonus amounts
- **NFC Settings**: Scan timeouts, simulation mode
- **Database**: File location, backup settings
- **GUI**: Window size, theme

## NFC Card Compatibility

- **Supported**: ISO14443-A cards (MIFARE Classic, NTAG, etc.)
- **Tested**: MIFARE Classic 1K, NTAG213/215/216
- **Reader**: ACR122U (recommended), other PC/SC compatible readers

## NFC Scanner Compatibility

This program works with **any PC/SC compatible NFC reader**, not just the ACR122U:

### ✅ Supported Scanners
- **ACR122U** (most common and well-tested)
- **ACR1252U, ACR1255U** (other ACS readers)
- **Identiv uTrust series** (3700F, 4700F, etc.)
- **OMNIKEY series** (HID Global readers)
- **Any Windows PC/SC compatible NFC reader**

### Scanner Driver Installation

**If your scanner is not automatically detected:**

1. **Check Device Manager**
   - Open Device Manager (`devmgmt.msc`)
   - Look for your NFC reader under "Smart card readers" or "Universal Serial Bus controllers"
   - If it shows with a yellow warning, drivers are needed

2. **Download Official Drivers**
   - **ACR122U**: Download from [ACS website](https://www.acs.com.hk/en/driver/3/acr122u-usb-nfc-reader/)
   - **Other readers**: Visit manufacturer's website for official drivers
   - Install the PC/SC driver package

3. **Verify Smart Card Service**
   - Press `Win + R`, type `services.msc`
   - Find "Smart Card" service
   - Ensure it's set to "Automatic" and "Running"

4. **Test Scanner Recognition**
   - After installing drivers, restart the application
   - The program will automatically detect any available PC/SC readers
   - Check console output for "Found reader: [Your Scanner Name]"

### Universal Driver Solution

If official drivers don't work, try **WinUSB drivers**:
1. Download [Zadig](https://zadig.akeo.ie/)
2. Run as administrator
3. Select your NFC reader
4. Choose "WinUSB" driver and install

**Note**: The program automatically uses the first available PC/SC reader if multiple are connected.

## Troubleshooting

### NFC Reader Issues

1. **No Reader Detected**
   - Check USB connection
   - Verify Smart Card service is running: `services.msc` → Smart Card
   - Try different USB port

2. **Card Not Detected**
   - Ensure card is placed flat on reader
   - Check card compatibility (ISO14443-A)
   - Clean reader surface

3. **Application Won't Start**
   - Run: `python -m pip install --upgrade pyscard`
   - Check Python version (3.7+ required)

### Simulation Mode

If no NFC hardware is available, the application can run in simulation mode:
- Edit `config.ini`: Set `auto_simulation = True`
- Simulated cards will occasionally appear for testing

## Development

### Core Modules

- **main.py**: GUI application using tkinter
- **nfc_manager.py**: NFC operations using PySCard/PC/SC
- **customer_database.py**: SQLite database management
- **loyalty_manager.py**: Business logic and calculations
- **dialogs.py**: Customer registration and management dialogs

### Adding Features

1. **New Reward Types**: Edit `loyalty_manager.py`
2. **GUI Changes**: Modify `main.py` and `dialogs.py`
3. **Database Schema**: Update `customer_database.py`
4. **NFC Operations**: Extend `nfc_manager.py`

## Security Considerations

⚠️ **Development Notice**: This application was developed quickly to get a functional loyalty program up and running. While it works well for its intended purpose, there are several security considerations to be aware of:

### Current Security Status

This is an **offline-first application** which significantly reduces many common security risks (no web vulnerabilities, remote attacks, or API exploits). However, being a rapid development project, some security features are planned for future implementation:

### Known Areas for Future Enhancement

1. **Database Security**
   - Currently uses unencrypted SQLite database
   - Customer data is stored in plain text
   - **Future**: Database encryption and access controls

2. **NFC Card Security**  
   - Cards identified by UID only (no cryptographic authentication)
   - Potential for card cloning/duplication
   - **Future**: HMAC-based card authentication

3. **Configuration Protection**
   - Business settings stored in plain text config file
   - **Future**: Configuration file integrity protection

4. **Data Validation**
   - Basic validation in place, room for improvement
   - **Future**: Enhanced business rule validation and limits

5. **Audit Trail**
   - Transaction logging present but no tamper protection
   - **Future**: Cryptographic audit trail integrity

### Current Mitigations

- **SQL Injection Protected**: Uses parameterized queries throughout
- **No Dangerous Functions**: No eval(), exec(), or shell execution
- **Input Validation**: Email regex and data type checking
- **Offline Security**: No network exposure reduces attack surface significantly

### Recommended Usage

This application is suitable for:
- ✅ Small to medium retail businesses
- ✅ Environments with good physical security
- ✅ Testing and development purposes
- ✅ Situations where rapid deployment is prioritized

Consider additional security measures for:
- ⚠️ High-value transactions
- ⚠️ Sensitive customer environments  
- ⚠️ Multi-location deployments

### Future Development

Security enhancements are planned for future versions, including database encryption, card authentication, and enhanced audit capabilities. The current version prioritizes functionality and rapid deployment while maintaining basic security best practices.

## License

This project is provided as-is for educational and commercial use.

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Verify all requirements are installed
3. Test with simulation mode if hardware issues persist
   - Enter purchase amount
   - Click "Process Purchase" to award points

5. **Redeem Points**:
   - Scan customer's card
   - Click "Redeem Points"
   - Select reward or enter custom point amount

## File Structure

```
LoyaltySystem/
├── main.py                 # Main application entry point
├── nfc_manager.py          # NFC reading functionality
├── customer_database.py    # Database operations
├── loyalty_manager.py      # Loyalty program logic
├── dialogs.py             # GUI dialog windows
├── config.ini             # Configuration settings
├── requirements.txt       # Python dependencies
├── loyalty_customers.db   # SQLite database (created automatically)
└── README.md             # This file
```

## Configuration

Edit `config.ini` to customize:

- **Points Rate**: Points earned per dollar spent
- **Bonus Multipliers**: New member, high spender, frequent visitor bonuses
- **NFC Settings**: Simulation mode, scan timeout
- **Database**: File location and backup settings

## NFC Hardware Setup

### Supported Readers
- Sony RC-S380 (PaSoRi)
- ACR122U
- Other readers compatible with nfcpy

### Installation Notes
- **Windows**: May require libusb drivers
- **Linux**: May need udev rules for USB access
- **macOS**: Should work out of the box with supported readers

### Testing Without Hardware
Set `simulation_mode = True` in config.ini to test without physical NFC hardware.

## Database Schema

The application uses SQLite with three main tables:

1. **customers**: Customer information and points balance
2. **transactions**: Transaction history and point changes
3. **rewards**: Available rewards and their point costs

## Usage Tips

1. **Card Registration**: Each NFC card should be registered to one customer
2. **Point Calculation**: Points = Purchase Amount × Points Rate × Multipliers
3. **Tier Benefits**: Higher tiers earn more points per dollar
4. **Backup**: Regular database backups recommended via Settings menu
5. **Reports**: View customer summaries and program statistics

## Troubleshooting

### NFC Reader Not Detected
- Check USB connection
- Verify driver installation
- Try different USB port
- Enable simulation mode for testing

### Database Issues
- Check file permissions
- Ensure SQLite is available
- Use backup/restore from Settings menu

### Performance
- Application handles hundreds of customers efficiently
- Large transaction histories may slow report generation
- Consider periodic database maintenance

## Development

### Adding New Features
- Rewards: Modify `customer_database.py` rewards table
- Multipliers: Update `loyalty_manager.py` calculations
- UI: Add dialogs in `dialogs.py`

### Testing
- Use simulation mode for development
- Generate test data via Settings menu
- Manual card entry for specific scenarios

## License

This project is open source. Modify and distribute as needed.

## Support

For issues or questions:
1. Check configuration settings
2. Enable simulation mode for testing
3. Review database schema
4. Check NFC hardware compatibility
