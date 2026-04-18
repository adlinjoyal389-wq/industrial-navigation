import sqlite3
from datetime import datetime

class Database:
    def __init__(self, db_name='hospital.db'):
        self.db_name = db_name
        self.init_database()
    
    def get_connection(self):
        return sqlite3.connect(self.db_name)
    
    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Create hospitals table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS hospitals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                address TEXT,
                phone TEXT,
                email TEXT,
                rating FLOAT DEFAULT 0.0,
                total_ratings INTEGER DEFAULT 0
            )
        ''')
        
        # Create doctors table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hospital_id INTEGER,
                name TEXT NOT NULL,
                specialization TEXT,
                experience INTEGER,
                qualification TEXT,
                rating FLOAT DEFAULT 0.0,
                total_ratings INTEGER DEFAULT 0,
                available BOOLEAN DEFAULT 1,
                FOREIGN KEY (hospital_id) REFERENCES hospitals (id)
            )
        ''')
        
        # Create appointments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_name TEXT NOT NULL,
                patient_phone TEXT,
                patient_email TEXT,
                hospital_id INTEGER,
                doctor_id INTEGER,
                appointment_date DATE,
                appointment_time TEXT,
                status TEXT DEFAULT 'confirmed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (hospital_id) REFERENCES hospitals (id),
                FOREIGN KEY (doctor_id) REFERENCES doctors (id)
            )
        ''')
        
        # Insert sample data
        self.insert_sample_data(cursor)
        
        conn.commit()
        conn.close()
    
    def insert_sample_data(self, cursor):
        # Check if hospitals exist
        cursor.execute("SELECT COUNT(*) FROM hospitals")
        if cursor.fetchone()[0] == 0:
            hospitals = [
                ('City General Hospital', '123 Main St, City', '555-0100', 'info@citygeneral.com', 4.5, 120),
                ('St. Mary\'s Medical Center', '456 Oak Ave, City', '555-0200', 'contact@stmarys.com', 4.8, 200),
                ('Community Health Clinic', '789 Pine Rd, City', '555-0300', 'appointments@communityhealth.com', 4.2, 80)
            ]
            cursor.executemany('''
                INSERT INTO hospitals (name, address, phone, email, rating, total_ratings)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', hospitals)
            
            # Get hospital IDs
            cursor.execute("SELECT id FROM hospitals")
            hospital_ids = [row[0] for row in cursor.fetchall()]
            
            # Insert doctors
            doctors = [
                # City General Hospital
                (hospital_ids[0], 'Dr. John Smith', 'Cardiology', 15, 'MD, FACC', 4.7, 50, 1),
                (hospital_ids[0], 'Dr. Sarah Johnson', 'Pediatrics', 10, 'MD, FAAP', 4.9, 45, 1),
                (hospital_ids[0], 'Dr. Michael Brown', 'Orthopedics', 12, 'MD, FACS', 4.5, 38, 0),
                
                # St. Mary's Medical Center
                (hospital_ids[1], 'Dr. Emily Davis', 'Neurology', 20, 'MD, PhD', 4.9, 75, 1),
                (hospital_ids[1], 'Dr. Robert Wilson', 'Dermatology', 8, 'MD', 4.3, 30, 1),
                (hospital_ids[1], 'Dr. Lisa Anderson', 'Cardiology', 14, 'MD, FACC', 4.8, 60, 1),
                
                # Community Health Clinic
                (hospital_ids[2], 'Dr. James Taylor', 'Family Medicine', 25, 'MD, FAAFP', 4.6, 90, 1),
                (hospital_ids[2], 'Dr. Maria Garcia', 'Pediatrics', 7, 'MD', 4.4, 25, 0)
            ]
            cursor.executemany('''
                INSERT INTO doctors (hospital_id, name, specialization, experience, qualification, rating, total_ratings, available)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', doctors)