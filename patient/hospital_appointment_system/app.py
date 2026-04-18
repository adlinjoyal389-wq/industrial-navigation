from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from database import Database
from decision_tree import DecisionTree
from datetime import datetime
import sqlite3

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
db = Database()
decision_tree = DecisionTree(db)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/hospitals')
def hospitals():
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM hospitals ORDER BY rating DESC')
    hospitals = cursor.fetchall()
    conn.close()
    return render_template('hospitals.html', hospitals=hospitals)

@app.route('/hospital/<int:hospital_id>')
def hospital_details(hospital_id):
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Get hospital details
    cursor.execute('SELECT * FROM hospitals WHERE id = ?', [hospital_id])
    hospital = cursor.fetchone()
    
    # Get doctors at this hospital
    cursor.execute('''
        SELECT * FROM doctors 
        WHERE hospital_id = ? 
        ORDER BY rating DESC, experience DESC
    ''', [hospital_id])
    doctors = cursor.fetchall()
    
    conn.close()
    return render_template('doctors.html', hospital=hospital, doctors=doctors)

@app.route('/find_doctor', methods=['POST'])
def find_doctor():
    data = request.json
    hospital_id = data.get('hospital_id')
    specialization = data.get('specialization')
    
    best_doctor = decision_tree.find_best_doctor(hospital_id, specialization)
    
    if best_doctor:
        return jsonify({
            'success': True,
            'doctor': {
                'id': best_doctor[0],
                'name': best_doctor[3],
                'specialization': best_doctor[4],
                'hospital_id': best_doctor[1],
                'rating': best_doctor[6],
                'experience': best_doctor[5]
            }
        })
    else:
        return jsonify({
            'success': False,
            'message': 'No doctors available at the moment'
        })

@app.route('/get_alternatives', methods=['POST'])
def get_alternatives():
    data = request.json
    hospital_id = data.get('hospital_id')
    doctor_id = data.get('doctor_id')
    
    alternatives = decision_tree.get_alternative_doctors(hospital_id, doctor_id)
    
    alt_list = []
    for alt in alternatives:
        alt_list.append({
            'id': alt[0],
            'name': alt[3],
            'specialization': alt[4],
            'hospital': alt[11],
            'rating': alt[6],
            'experience': alt[5]
        })
    
    return jsonify({'alternatives': alt_list})

@app.route('/book_appointment', methods=['POST'])
def book_appointment():
    data = request.json
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO appointments 
            (patient_name, patient_phone, patient_email, hospital_id, doctor_id, 
             appointment_date, appointment_time, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['patient_name'],
            data['patient_phone'],
            data['patient_email'],
            data['hospital_id'],
            data['doctor_id'],
            data['appointment_date'],
            data['appointment_time'],
            'confirmed'
        ))
        
        appointment_id = cursor.lastrowid
        conn.commit()
        
        # Store appointment in session for display
        if 'recent_appointments' not in session:
            session['recent_appointments'] = []
        
        appointment_info = {
            'id': appointment_id,
            'patient_name': data['patient_name'],
            'doctor_name': data['doctor_name'],
            'hospital_name': data['hospital_name'],
            'date': data['appointment_date'],
            'time': data['appointment_time']
        }
        
        recent = session.get('recent_appointments', [])
        recent.insert(0, appointment_info)
        if len(recent) > 5:  # Keep only last 5 appointments
            recent = recent[:5]
        session['recent_appointments'] = recent
        
        return jsonify({
            'success': True,
            'message': 'Appointment booked successfully!',
            'appointment_id': appointment_id
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        })
    
    finally:
        conn.close()

@app.route('/rate_doctor', methods=['POST'])
def rate_doctor():
    data = request.json
    doctor_id = data['doctor_id']
    rating = data['rating']
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE doctors 
        SET rating = (rating * total_ratings + ?) / (total_ratings + 1),
            total_ratings = total_ratings + 1
        WHERE id = ?
    ''', (rating, doctor_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/rate_hospital', methods=['POST'])
def rate_hospital():
    data = request.json
    hospital_id = data['hospital_id']
    rating = data['rating']
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE hospitals 
        SET rating = (rating * total_ratings + ?) / (total_ratings + 1),
            total_ratings = total_ratings + 1
        WHERE id = ?
    ''', (rating, hospital_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True)