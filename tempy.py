#!/usr/bin/env python3
import time
import smbus2
import bme280
import logging
import sys
import csv
import os

# --- FILE CONFIGURATION ---
CSV_FILE = "sensor_data.csv"
LOG_FILE = "app_status.log"

# --- LOGGING CONFIGURATION (for status and errors only) ---
# Configure the root logger to handle status messages and errors
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        # File Handler: Writes only status/error logs to a dedicated file
        logging.FileHandler(LOG_FILE, mode='a'),
        # Stream Handler: Writes status/error logs to the console
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('BME280_App')
logger.setLevel(logging.INFO)

# --- SENSOR CONFIGURATION ---
address = 0x76

# Initialize I2C bus
try:
    bus = smbus2.SMBus(1)
    calibration_params = bme280.load_calibration_params(bus, address)
    logger.info("I2C bus and BME280 calibration initialized successfully.")
except FileNotFoundError:
    logger.error("I2C bus 1 not found. Ensure the script is run on a Raspberry Pi or device with I2C enabled.")
    sys.exit(1)
except Exception as e:
    logger.error(f"Failed to initialize BME280 sensor: {e}")
    sys.exit(1)


readcycles = 1
barocal = 4.95
log_interval = 2 # seconds between readings

def celsius_to_fahrenheit(celsius):
    """Converts temperature from Celsius to Fahrenheit."""
    return (celsius * 9/5) + 32

def initialize_csv(filename):
    """Initializes the CSV file by writing headers if the file does not exist."""
    if not os.path.exists(filename):
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Timestamp', 'Temp_C', 'Temp_F', 'Pressure_inHg', 'Humidity_pct'])
            logger.info(f"Created new CSV file and wrote headers to '{filename}'.")
    else:
        logger.info(f"Appending data to existing CSV file '{filename}'.")


def log_reading_to_csv(temp_c, temp_f, pressure_inhg, humidity):
    """Appends sensor readings as a new row to the CSV file."""
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    
    # Data to write to CSV
    row = [
        timestamp,
        f"{temp_c:.1f}",
        f"{temp_f:.1f}",
        f"{pressure_inhg:.2f}",
        f"{humidity:.1f}"
    ]
    
    try:
        with open(CSV_FILE, 'a', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(row)
            
        # Also print to console for real-time monitoring
        console_output = (
            f"DATA LOGGED | T: {temp_c:.1f}°C / {temp_f:.1f}°F | P: {pressure_inhg:.2f} inHg | H: {humidity:.1f}%"
        )
        print(console_output)
        
    except Exception as e:
        logger.error(f"Failed to write to CSV file: {e}")


# --- MAIN LOOP ---
initialize_csv(CSV_FILE)
x = 0
logger.info(f"Starting BME280 reading loop. Sensor data being written to '{CSV_FILE}'...")

while x < readcycles:
    try:
        # Read sensor data
        data = bme280.sample(bus, address, calibration_params)

        # Extract and convert data
        temperature_celsius = data.temperature
        pressure = (data.pressure * 0.02953) + barocal 
        humidity = data.humidity
        temperature_fahrenheit = celsius_to_fahrenheit(temperature_celsius)

        # Log the readings to the CSV file
        log_reading_to_csv(temperature_celsius, temperature_fahrenheit, pressure, humidity)

        time.sleep(log_interval)
        x += 1

    except KeyboardInterrupt:
        logger.warning('Program manually stopped by user (Ctrl+C).')
        break
    except Exception as e:
        logger.error(f'An unexpected error occurred during reading cycle {x}: {str(e)}', exc_info=True)
        break

logger.info('BME280 reading program finished.')
