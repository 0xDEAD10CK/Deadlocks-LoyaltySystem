"""
NFC Manager Module - PySCard Implementation
Handles all NFC card reading operations using PySCard (PC/SC)
This is more reliable on Windows than nfcpy
"""

import threading
import time
from typing import Optional
import binascii

try:
    from smartcard.System import readers
    from smartcard.util import toHexString, toBytes
    from smartcard.CardType import AnyCardType
    from smartcard.CardRequest import CardRequest
    from smartcard.Exceptions import CardRequestTimeoutException, NoCardException
    PYSCARD_AVAILABLE = True
except ImportError:
    PYSCARD_AVAILABLE = False


class NFCManager:
    """NFC Manager using PySCard (PC/SC) for better Windows compatibility"""
    
    def __init__(self):
        self.reader = None
        self.connection = None
        self.connected = False
        self.last_card_id = None
        self.reader_name = None
        self.connect()
        
    def connect(self) -> bool:
        """Connect to NFC reader using PC/SC"""
        if not PYSCARD_AVAILABLE:
            print("❌ PySCard not available. Install with: pip install pyscard")
            print("Switching to simulation mode...")
            self.connected = False
            return False
        
        try:
            # Get list of available readers
            available_readers = readers()
            
            if not available_readers:
                print("❌ No smart card readers found")
                print("Make sure ACR122U is plugged in and drivers are installed")
                self.connected = False
                return False
            
            # Find ACR122U reader
            acr122u_reader = None
            for reader in available_readers:
                reader_name = str(reader)
                print(f"Found reader: {reader_name}")
                
                if any(keyword in reader_name.upper() for keyword in ['ACR122', 'ACS', 'PICC']):
                    acr122u_reader = reader
                    self.reader_name = reader_name
                    break
            
            if not acr122u_reader:
                # Use first available reader if no ACR122U found
                acr122u_reader = available_readers[0]
                self.reader_name = str(acr122u_reader)
                print(f"⚠️ No ACR122U found, using: {self.reader_name}")
            
            self.reader = acr122u_reader
            self.connected = True
            
            print(f"✓ NFC Reader connected: {self.reader_name}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to connect to NFC reader: {e}")
            print("Make sure:")
            print("1. ACR122U is plugged in")
            print("2. Smart card drivers are installed")
            print("3. No other applications are using the reader")
            self.connected = False
            return False
    
    def is_connected(self) -> bool:
        """Check if NFC reader is connected"""
        return self.connected and self.reader is not None
    
    def scan_for_card(self, timeout: float = 1.0) -> Optional[str]:
        """
        Scan for NFC card and return card ID
        Returns card ID as string if found, None otherwise
        """
        if not self.connected:
            return self._simulate_card_scan()
        
        try:
            # Create card request
            cardtype = AnyCardType()
            cardrequest = CardRequest(timeout=timeout, cardType=cardtype, readers=[self.reader])
            
            # Wait for card
            cardservice = cardrequest.waitforcard()
            
            if cardservice:
                # Connect to card
                cardservice.connection.connect()
                self.connection = cardservice.connection
                
                # Get ATR (Answer to Reset) which contains card info
                atr = cardservice.connection.getATR()
                
                # For most NFC cards, we need to send commands to get the UID
                card_id = self._get_card_uid()
                
                # Disconnect from card
                cardservice.connection.disconnect()
                self.connection = None
                
                if card_id:
                    # Debouncing - avoid duplicate readings
                    if card_id != self.last_card_id:
                        self.last_card_id = card_id
                        print(f"Card detected: {card_id}")
                        
                        # Clear last card after delay
                        threading.Timer(2.0, lambda: setattr(self, 'last_card_id', None)).start()
                        
                        return card_id
                
        except CardRequestTimeoutException:
            # Normal - no card present
            pass
        except NoCardException:
            # Normal - card removed
            pass
        except Exception as e:
            error_msg = str(e).lower()
            if "sharing violation" in error_msg:
                print("⚠️ Reader busy - another application may be using it")
            elif "timeout" not in error_msg:
                print(f"NFC scan error: {e}")
        
        return None
    
    def _get_card_uid(self) -> Optional[str]:
        """Get card UID using APDU commands"""
        if not self.connection:
            return None
        
        try:
            # Different commands to try for getting UID
            uid_commands = [
                # ISO14443-A Get UID
                [0xFF, 0xCA, 0x00, 0x00, 0x00],
                # Alternative UID command
                [0xFF, 0x00, 0x00, 0x00, 0x04, 0xD4, 0x4A, 0x01, 0x00],
                # MIFARE Classic UID
                [0xFF, 0xCA, 0x00, 0x00, 0x04],
            ]
            
            for command in uid_commands:
                try:
                    response, sw1, sw2 = self.connection.transmit(command)
                    
                    # Check if command was successful (0x9000 = success)
                    if sw1 == 0x90 and sw2 == 0x00 and response:
                        # Convert response to hex string
                        uid = ''.join([f'{b:02X}' for b in response])
                        if len(uid) >= 8:  # Valid UID should be at least 4 bytes
                            return uid
                        
                except Exception:
                    continue
            
            # If UID commands fail, try to extract from ATR
            if hasattr(self.connection, 'getATR'):
                atr = self.connection.getATR()
                if atr and len(atr) > 4:
                    # Use last 4-8 bytes of ATR as fallback UID
                    uid_bytes = atr[-8:] if len(atr) >= 8 else atr[-4:]
                    return ''.join([f'{b:02X}' for b in uid_bytes])
            
        except Exception as e:
            print(f"Error getting card UID: {e}")
        
        return None
    
    def _simulate_card_scan(self) -> Optional[str]:
        """Simulate card scanning when no hardware is available"""
        import random
        import configparser
        import os
        
        # Read simulation settings
        try:
            config = configparser.ConfigParser()
            config_path = os.path.join(os.path.dirname(__file__), 'config.ini')
            if os.path.exists(config_path):
                config.read(config_path)
                auto_simulation = config.getboolean('nfc', 'auto_simulation', fallback=False)
                simulation_probability = config.getfloat('nfc', 'simulation_probability', fallback=0.01)
            else:
                auto_simulation = False
                simulation_probability = 0.01
        except:
            auto_simulation = False
            simulation_probability = 0.01
        
        if not auto_simulation:
            return None
        
        # Random card simulation
        if random.random() < simulation_probability:
            test_cards = [
                "04A1B2C3D4E5F6",  # John Doe
                "04B2C3D4E5F6A7",  # Jane Smith
                "04C3D4E5F6A7B8",  # Bob Johnson
                "04D4E5F6A7B8C9"   # New customer
            ]
            
            card_id = random.choice(test_cards)
            if card_id != self.last_card_id:
                self.last_card_id = card_id
                threading.Timer(5.0, lambda: setattr(self, 'last_card_id', None)).start()
                return card_id
        
        return None
    
    def read_card_data(self, card_id: str) -> Optional[dict]:
        """Read additional data from NFC card"""
        if not self.connected:
            return None
        
        return {
            'card_id': card_id,
            'card_type': 'ISO14443-A',
            'reader': self.reader_name
        }
    
    def write_card_data(self, card_id: str, data: dict) -> bool:
        """Write data to NFC card (placeholder)"""
        if not self.connected:
            return False
        
        # Placeholder for future implementation
        print(f"Writing data to card {card_id}: {data}")
        return True
    
    def cleanup(self):
        """Clean up NFC connection"""
        print("Cleaning up NFC connection...")
        
        try:
            if self.connection:
                self.connection.disconnect()
                self.connection = None
            
            self.reader = None
            self.connected = False
            
            print("✓ NFC Reader disconnected successfully")
            
        except Exception as e:
            print(f"Error during cleanup: {e}")
    
    def force_disconnect(self):
        """Force disconnect - same as cleanup for PC/SC"""
        self.cleanup()


class NFCCardSimulator:
    """Simple card simulator for testing"""
    
    def __init__(self):
        self.simulation_active = True
        self.test_cards = [
            {"id": "04A1B2C3D4E5F6", "name": "John Doe", "points": 150},
            {"id": "04B2C3D4E5F6A7", "name": "Jane Smith", "points": 300},
            {"id": "04C3D4E5F6A7B8", "name": "Bob Johnson", "points": 75},
            {"id": "04D4E5F6A7B8C9", "name": "Alice Brown", "points": 500}
        ]
    
    def get_random_card(self) -> Optional[dict]:
        """Get a random test card"""
        import random
        if random.random() < 0.15:
            return random.choice(self.test_cards)
        return None
    
    def stop_simulation(self):
        """Stop simulation"""
        self.simulation_active = False
