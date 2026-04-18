"""
Hospital Navigation System - Backend Server
Provides API endpoints for hospital navigation, routing, and appointments
"""
from flask import Flask, jsonify, request, render_template, send_from_directory
from flask_cors import CORS
import json
import heapq
from datetime import datetime, timedelta
import random
from typing import Dict, List, Tuple, Optional
import os

app = Flask(__name__, 
           static_folder='../frontend',
           template_folder='../frontend')
CORS(app)  # Enable CORS for all routes

# ==================== HOSPITAL DATA MODELS ====================

class HospitalNode:
    """Represents a location point in the hospital"""
    def __init__(self, id: int, name: str, node_type: str, x: float, y: float, 
                 floor: int = 1, description: str = ""):
        self.id = id
        self.name = name
        self.type = node_type  # 'entrance', 'department', 'room', 'elevator', 'stairs', etc.
        self.x = x
        self.y = y
        self.floor = floor
        self.description = description
        self.connections = []  # List of (node_id, distance, floor_change)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'x': self.x,
            'y': self.y,
            'floor': self.floor,
            'description': self.description,
            'connections': self.connections
        }

class HospitalDepartment:
    """Represents a hospital department"""
    def __init__(self, id: int, name: str, description: str, services: List[str],
                 floor: int, x: float, y: float):
        self.id = id
        self.name = name
        self.description = description
        self.services = services
        self.floor = floor
        self.x = x
        self.y = y
        self.wait_time = random.randint(10, 60)  # Simulated wait time in minutes
        self.doctors = []
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'services': self.services,
            'floor': self.floor,
            'x': self.x,
            'y': self.y,
            'wait_time': self.wait_time,
            'doctor_count': len(self.doctors)
        }

class Doctor:
    """Represents a doctor in the hospital"""
    def __init__(self, id: int, name: str, department: str, specialization: str,
                 room: str, floor: int, x: float, y: float):
        self.id = id
        self.name = name
        self.department = department
        self.specialization = specialization
        self.room = room
        self.floor = floor
        self.x = x
        self.y = y
        self.availability = self._generate_availability()
    
    def _generate_availability(self):
        """Generate random availability schedule"""
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        availability = []
        for day in days:
            if random.random() > 0.2:  # 80% chance of working each day
                start_hour = random.randint(8, 10)
                end_hour = start_hour + random.randint(6, 8)
                availability.append({
                    'day': day,
                    'start': f"{start_hour}:00",
                    'end': f"{end_hour}:00",
                    'slots': self._generate_time_slots(start_hour, end_hour)
                })
        return availability
    
    def _generate_time_slots(self, start: int, end: int):
        """Generate 30-minute time slots"""
        slots = []
        current = start
        while current < end:
            slots.append({
                'time': f"{current}:00",
                'available': random.choice([True, False])
            })
            slots.append({
                'time': f"{current}:30",
                'available': random.choice([True, False])
            })
            current += 1
        return slots[:16]  # Max 16 slots per day
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'department': self.department,
            'specialization': self.specialization,
            'room': self.room,
            'floor': self.floor,
            'x': self.x,
            'y': self.y,
            'availability': self.availability
        }

# ==================== HOSPITAL GRAPH & NAVIGATION ====================

class HospitalNavigationSystem:
    """Main navigation system for the hospital"""
    
    def __init__(self):
        self.nodes = {}
        self.departments = {}
        self.doctors = {}
        self.appointments = []
        self._initialize_hospital()
        self._create_connections()
    
    def _initialize_hospital(self):
        """Initialize hospital data"""
        # Initialize nodes (locations)
        nodes_data = [
            # Ground Floor (Floor 1)
            (1, "Main Entrance", "entrance", 50, 300, 1, "Main hospital entrance"),
            (2, "Reception Desk", "reception", 150, 300, 1, "Information and registration"),
            (3, "Emergency Entrance", "emergency", 50, 100, 1, "24/7 Emergency services"),
            (4, "Pharmacy", "pharmacy", 250, 400, 1, "Medicine dispensing"),
            (5, "Cafeteria", "cafeteria", 400, 300, 1, "Food court"),
            (6, "Elevator Bank A", "elevator", 200, 200, 1, "Elevators to all floors"),
            (7, "Stairs A", "stairs", 220, 200, 1, "Staircase"),
            (8, "Restroom G1", "restroom", 300, 350, 1, "Ground floor restroom"),
            (9, "ATM", "atm", 80, 350, 1, "Cash machine"),
            (10, "Waiting Area", "waiting", 180, 250, 1, "General waiting area"),
            
            # First Floor (Floor 2)
            (11, "Cardiology", "department", 150, 200, 2, "Heart care department"),
            (12, "Orthopedics", "department", 250, 200, 2, "Bone and joint care"),
            (13, "Pediatrics", "department", 350, 200, 2, "Child healthcare"),
            (14, "Elevator Bank A (Floor 2)", "elevator", 200, 150, 2, "Elevators"),
            (15, "Stairs A (Floor 2)", "stairs", 220, 150, 2, "Staircase"),
            (16, "Doctor Lounge", "lounge", 100, 100, 2, "Doctors' common area"),
            (17, "Nursing Station 2A", "nursing", 300, 100, 2, "Nurses station"),
            (18, "Restroom F1", "restroom", 400, 150, 2, "First floor restroom"),
            
            # Second Floor (Floor 3)
            (19, "Radiology", "department", 200, 250, 3, "X-Ray and scans"),
            (20, "Laboratory", "department", 300, 250, 3, "Medical tests lab"),
            (21, "ICU", "department", 150, 150, 3, "Intensive Care Unit"),
            (22, "Operation Theater", "operation", 250, 150, 3, "Surgery rooms"),
            (23, "Elevator Bank A (Floor 3)", "elevator", 200, 200, 3, "Elevators"),
            (24, "Stairs A (Floor 3)", "stairs", 220, 200, 3, "Staircase"),
            (25, "Recovery Rooms", "recovery", 350, 200, 3, "Post-operation recovery"),
            
            # Additional nodes
            (26, "Parking Entrance", "parking", 30, 400, 1, "Parking lot entrance"),
            (27, "Billing Counter", "billing", 350, 350, 1, "Payment and billing"),
            (28, "Blood Bank", "bloodbank", 100, 250, 2, "Blood donation center"),
            (29, "Maternity Ward", "maternity", 400, 250, 2, "Childbirth and newborn care"),
            (30, "Physiotherapy", "physio", 200, 300, 2, "Rehabilitation services"),
        ]
        
        for data in nodes_data:
            node = HospitalNode(*data)
            self.nodes[node.id] = node
        
        # Initialize departments
        departments_data = [
            (1, "Cardiology", "Heart and cardiovascular care", 
             ["ECG", "Echocardiography", "Stress Test", "Angioplasty"], 2, 150, 200),
            (2, "Orthopedics", "Bone and joint treatment",
             ["Fracture Care", "Joint Replacement", "Arthroscopy", "Sports Medicine"], 2, 250, 200),
            (3, "Pediatrics", "Child healthcare",
             ["Vaccination", "Growth Monitoring", "Child Nutrition", "Neonatal Care"], 2, 350, 200),
            (4, "Radiology", "Medical imaging",
             ["X-Ray", "MRI", "CT Scan", "Ultrasound"], 3, 200, 250),
            (5, "Emergency", "24/7 Emergency care",
             ["Trauma", "Accident", "Critical Care", "Resuscitation"], 1, 50, 100),
            (6, "Laboratory", "Medical tests and analysis",
             ["Blood Tests", "Urine Analysis", "Pathology", "Microbiology"], 3, 300, 250),
            (7, "Maternity", "Pregnancy and childbirth",
             ["Prenatal Care", "Delivery", "Postnatal Care", "Neonatal ICU"], 2, 400, 250),
            (8, "Physiotherapy", "Rehabilitation services",
             ["Exercise Therapy", "Massage", "Electrotherapy", "Hydrotherapy"], 2, 200, 300),
        ]
        
        for data in departments_data:
            dept = HospitalDepartment(*data)
            self.departments[dept.id] = dept
        
        # Initialize doctors
        doctors_data = [
            (1, "Dr. Rajesh Sharma", "Cardiology", "Cardiologist", "Room 201", 2, 145, 195),
            (2, "Dr. Priya Patel", "Orthopedics", "Orthopedic Surgeon", "Room 202", 2, 255, 195),
            (3, "Dr. Amit Verma", "Pediatrics", "Pediatrician", "Room 203", 2, 355, 195),
            (4, "Dr. Sunita Reddy", "Radiology", "Radiologist", "Room 301", 3, 205, 245),
            (5, "Dr. Kumar Singh", "Emergency", "Emergency Physician", "ER-1", 1, 45, 95),
            (6, "Dr. Meena Kapoor", "Maternity", "Gynecologist", "Room 204", 2, 405, 245),
            (7, "Dr. Ravi Nair", "Physiotherapy", "Physiotherapist", "Room 205", 2, 205, 295),
            (8, "Dr. Anjali Desai", "Cardiology", "Cardiac Surgeon", "Room 206", 2, 155, 205),
            (9, "Dr. Vikram Joshi", "Orthopedics", "Spine Specialist", "Room 207", 2, 245, 205),
            (10, "Dr. Neha Gupta", "Pediatrics", "Neonatologist", "Room 208", 2, 345, 205),
        ]
        
        for data in doctors_data:
            doctor = Doctor(*data)
            self.doctors[doctor.id] = doctor
            # Add doctor to department
            for dept in self.departments.values():
                if dept.name == doctor.department:
                    dept.doctors.append(doctor)
    
    def _create_connections(self):
        """Create connections between nodes"""
        connections = [
            # Ground floor connections
            (1, 2, 10, 0),   # Entrance to Reception
            (1, 3, 20, 0),   # Entrance to Emergency
            (1, 26, 15, 0),  # Entrance to Parking
            (2, 4, 15, 0),   # Reception to Pharmacy
            (2, 6, 8, 0),    # Reception to Elevator
            (2, 10, 5, 0),   # Reception to Waiting Area
            (3, 6, 18, 0),   # Emergency to Elevator
            (4, 5, 20, 0),   # Pharmacy to Cafeteria
            (5, 8, 12, 0),   # Cafeteria to Restroom
            (6, 7, 2, 0),    # Elevator to Stairs
            (6, 14, 0, 1),   # Elevator to Floor 2 (vertical)
            (14, 23, 0, 1),  # Elevator Floor 2 to Floor 3 (vertical)
            
            # First floor connections
            (11, 14, 8, 0),  # Cardiology to Elevator
            (12, 14, 8, 0),  # Orthopedics to Elevator
            (13, 14, 8, 0),  # Pediatrics to Elevator
            (14, 15, 2, 0),  # Elevator to Stairs
            (14, 16, 12, 0), # Elevator to Doctor Lounge
            (14, 17, 15, 0), # Elevator to Nursing Station
            (14, 28, 20, 0), # Elevator to Blood Bank
            (11, 12, 10, 0), # Cardiology to Orthopedics
            (12, 13, 10, 0), # Orthopedics to Pediatrics
            (13, 29, 8, 0),  # Pediatrics to Maternity
            (29, 30, 12, 0), # Maternity to Physiotherapy
            
            # Second floor connections
            (19, 23, 8, 0),  # Radiology to Elevator
            (20, 23, 8, 0),  # Laboratory to Elevator
            (21, 23, 12, 0), # ICU to Elevator
            (22, 23, 8, 0),  # Operation Theater to Elevator
            (23, 24, 2, 0),  # Elevator to Stairs
            (23, 25, 15, 0), # Elevator to Recovery Rooms
            (19, 20, 10, 0), # Radiology to Laboratory
            (21, 22, 8, 0),  # ICU to Operation Theater
            
            # Stairs connections between floors
            (7, 15, 0, 1),   # Stairs G to Stairs 1
            (15, 24, 0, 1),  # Stairs 1 to Stairs 2
        ]
        
        for src_id, dest_id, distance, floor_change in connections:
            if src_id in self.nodes and dest_id in self.nodes:
                self.nodes[src_id].connections.append((dest_id, distance, floor_change))
                self.nodes[dest_id].connections.append((src_id, distance, floor_change))
    
    def find_shortest_path(self, start_node_id: int, end_node_id: int) -> Dict:
        """
        Find shortest path using Dijkstra's algorithm
        Returns path, distance, and instructions
        """
        if start_node_id not in self.nodes or end_node_id not in self.nodes:
            return {"error": "Invalid node IDs"}
        
        # Priority queue: (total_distance, current_node, path)
        pq = [(0, start_node_id, [])]
        distances = {node_id: float('inf') for node_id in self.nodes}
        distances[start_node_id] = 0
        
        while pq:
            current_distance, current_node, path = heapq.heappop(pq)
            
            if current_distance > distances[current_node]:
                continue
            
            path = path + [current_node]
            
            if current_node == end_node_id:
                return self._format_path_result(path, current_distance)
            
            for neighbor_id, weight, floor_change in self.nodes[current_node].connections:
                distance = current_distance + weight + (abs(floor_change) * 5)  # Penalty for floor changes
                
                if distance < distances[neighbor_id]:
                    distances[neighbor_id] = distance
                    heapq.heappush(pq, (distance, neighbor_id, path))
        
        return {"error": "No path found"}
    
    def _format_path_result(self, path_nodes: List[int], total_distance: float) -> Dict:
        """Format the path result with detailed instructions"""
        instructions = []
        total_time = total_distance * 2  # Assuming 2 seconds per unit distance
        
        for i in range(len(path_nodes) - 1):
            node1 = self.nodes[path_nodes[i]]
            node2 = self.nodes[path_nodes[i + 1]]
            
            # Find connection details
            for conn_id, dist, floor_change in node1.connections:
                if conn_id == path_nodes[i + 1]:
                    instruction = self._create_instruction(node1, node2, dist, floor_change, i)
                    instructions.append(instruction)
                    break
        
        return {
            "path_nodes": path_nodes,
            "path_details": [self.nodes[node_id].to_dict() for node_id in path_nodes],
            "total_distance": round(total_distance, 2),
            "estimated_time": round(total_time / 60, 2),  # Convert to minutes
            "instructions": instructions,
            "floor_changes": self._get_floor_changes(path_nodes)
        }
    
    def _create_instruction(self, node1: HospitalNode, node2: HospitalNode, 
                           distance: float, floor_change: int, step: int) -> Dict:
        """Create a human-readable instruction"""
        if floor_change > 0:
            action = f"Go up {floor_change} floor(s) using"
        elif floor_change < 0:
            action = f"Go down {abs(floor_change)} floor(s) using"
        else:
            action = "Walk to"
        
        if node2.type == "elevator":
            action += " elevator"
        elif node2.type == "stairs":
            action += " stairs"
        
        return {
            "step": step + 1,
            "from": node1.name,
            "to": node2.name,
            "action": action,
            "distance": distance,
            "floor_change": floor_change,
            "current_floor": node2.floor
        }
    
    def _get_floor_changes(self, path_nodes: List[int]) -> List[int]:
        """Get unique floors visited in the path"""
        floors = []
        for node_id in path_nodes:
            floor = self.nodes[node_id].floor
            if floor not in floors:
                floors.append(floor)
        return floors
    
    def search_departments(self, query: str) -> List[Dict]:
        """Search departments by name or service"""
        results = []
        query = query.lower()
        
        for dept in self.departments.values():
            if (query in dept.name.lower() or 
                query in dept.description.lower() or
                any(query in service.lower() for service in dept.services)):
                results.append(dept.to_dict())
        
        return results
    
    def search_doctors(self, query: str) -> List[Dict]:
        """Search doctors by name, department, or specialization"""
        results = []
        query = query.lower()
        
        for doctor in self.doctors.values():
            if (query in doctor.name.lower() or 
                query in doctor.department.lower() or
                query in doctor.specialization.lower()):
                results.append(doctor.to_dict())
        
        return results
    
    def book_appointment(self, doctor_id: int, patient_name: str, 
                        appointment_time: str, symptoms: str) -> Dict:
        """Book an appointment with a doctor"""
        if doctor_id not in self.doctors:
            return {"error": "Doctor not found"}
        
        appointment_id = len(self.appointments) + 1
        appointment = {
            "id": appointment_id,
            "doctor_id": doctor_id,
            "doctor_name": self.doctors[doctor_id].name,
            "patient_name": patient_name,
            "appointment_time": appointment_time,
            "symptoms": symptoms,
            "status": "confirmed",
            "booking_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "token_number": f"T{random.randint(1000, 9999)}"
        }
        
        self.appointments.append(appointment)
        return appointment
    
    def get_department_by_name(self, name: str) -> Optional[Dict]:
        """Get department by exact name"""
        for dept in self.departments.values():
            if dept.name.lower() == name.lower():
                return dept.to_dict()
        return None

# ==================== FLASK ROUTES ====================

# Initialize the hospital navigation system
hospital_nav = HospitalNavigationSystem()

@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html')

@app.route('/map')
def map_page():
    """Serve the interactive map page"""
    return render_template('map.html')

@app.route('/appointment')
def appointment_page():
    """Serve the appointment booking page"""
    return render_template('appointment.html')

@app.route('/emergency')
def emergency_page():
    """Serve the emergency services page"""
    return render_template('emergency.html')

# ==================== API ENDPOINTS ====================

@app.route('/api/hospital/nodes', methods=['GET'])
def get_all_nodes():
    """Get all hospital nodes"""
    nodes_list = [node.to_dict() for node in hospital_nav.nodes.values()]
    return jsonify({
        'success': True,
        'nodes': nodes_list,
        'total': len(nodes_list)
    })

@app.route('/api/hospital/departments', methods=['GET'])
def get_all_departments():
    """Get all hospital departments"""
    depts_list = [dept.to_dict() for dept in hospital_nav.departments.values()]
    return jsonify({
        'success': True,
        'departments': depts_list,
        'total': len(depts_list)
    })

@app.route('/api/hospital/doctors', methods=['GET'])
def get_all_doctors():
    """Get all doctors"""
    doctors_list = [doc.to_dict() for doc in hospital_nav.doctors.values()]
    return jsonify({
        'success': True,
        'doctors': doctors_list,
        'total': len(doctors_list)
    })

@app.route('/api/hospital/search/departments', methods=['GET'])
def search_departments_api():
    """Search departments"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({'success': False, 'error': 'Query parameter required'})
    
    results = hospital_nav.search_departments(query)
    return jsonify({
        'success': True,
        'query': query,
        'results': results,
        'count': len(results)
    })

@app.route('/api/hospital/search/doctors', methods=['GET'])
def search_doctors_api():
    """Search doctors"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({'success': False, 'error': 'Query parameter required'})
    
    results = hospital_nav.search_doctors(query)
    return jsonify({
        'success': True,
        'query': query,
        'results': results,
        'count': len(results)
    })

@app.route('/api/navigation/path', methods=['POST'])
def get_navigation_path():
    """Calculate navigation path between two points"""
    data = request.json
    start_id = data.get('start_id')
    end_id = data.get('end_id')
    
    if not start_id or not end_id:
        return jsonify({'success': False, 'error': 'Start and end IDs required'})
    
    try:
        start_id = int(start_id)
        end_id = int(end_id)
    except ValueError:
        return jsonify({'success': False, 'error': 'Invalid ID format'})
    
    path_result = hospital_nav.find_shortest_path(start_id, end_id)
    
    if 'error' in path_result:
        return jsonify({'success': False, 'error': path_result['error']})
    
    return jsonify({
        'success': True,
        'navigation': path_result
    })

@app.route('/api/navigation/from-to', methods=['POST'])
def navigate_from_to():
    """Navigate from start location to destination by name"""
    data = request.json
    start_name = data.get('start')
    end_name = data.get('end')
    
    if not start_name or not end_name:
        return jsonify({'success': False, 'error': 'Start and end locations required'})
    
    # Find nodes by name
    start_node = None
    end_node = None
    
    for node in hospital_nav.nodes.values():
        if node.name.lower() == start_name.lower():
            start_node = node
        if node.name.lower() == end_name.lower():
            end_node = node
    
    if not start_node:
        return jsonify({'success': False, 'error': f'Start location "{start_name}" not found'})
    if not end_node:
        return jsonify({'success': False, 'error': f'Destination "{end_name}" not found'})
    
    path_result = hospital_nav.find_shortest_path(start_node.id, end_node.id)
    
    if 'error' in path_result:
        return jsonify({'success': False, 'error': path_result['error']})
    
    return jsonify({
        'success': True,
        'start': start_node.name,
        'destination': end_node.name,
        'navigation': path_result
    })

@app.route('/api/appointment/book', methods=['POST'])
def book_appointment_api():
    """Book an appointment"""
    data = request.json
    
    required_fields = ['doctor_id', 'patient_name', 'appointment_time', 'symptoms']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing field: {field}'})
    
    try:
        doctor_id = int(data['doctor_id'])
    except ValueError:
        return jsonify({'success': False, 'error': 'Invalid doctor ID'})
    
    appointment = hospital_nav.book_appointment(
        doctor_id=doctor_id,
        patient_name=data['patient_name'],
        appointment_time=data['appointment_time'],
        symptoms=data['symptoms']
    )
    
    if 'error' in appointment:
        return jsonify({'success': False, 'error': appointment['error']})
    
    return jsonify({
        'success': True,
        'appointment': appointment,
        'message': 'Appointment booked successfully!'
    })

@app.route('/api/appointment/cancel/<int:appointment_id>', methods=['DELETE'])
def cancel_appointment(appointment_id):
    """Cancel an appointment"""
    # In a real application, you would remove or mark as cancelled
    return jsonify({
        'success': True,
        'message': f'Appointment {appointment_id} cancelled successfully'
    })

@app.route('/api/hospital/emergency', methods=['GET'])
def get_emergency_info():
    """Get emergency department information"""
    emergency_dept = hospital_nav.get_department_by_name("Emergency")
    if not emergency_dept:
        return jsonify({'success': False, 'error': 'Emergency department not found'})
    
    # Find emergency doctors
    emergency_doctors = []
    for doctor in hospital_nav.doctors.values():
        if doctor.department == "Emergency":
            emergency_doctors.append(doctor.to_dict())
    
    return jsonify({
        'success': True,
        'emergency_department': emergency_dept,
        'doctors': emergency_doctors,
        'emergency_contact': '108',
        'helpline': '1800-123-4567',
        'ambulance_contact': '102',
        'services': ['Trauma Care', 'Accident Emergency', 'Critical Care', 'Resuscitation']
    })

@app.route('/api/hospital/stats', methods=['GET'])
def get_hospital_stats():
    """Get hospital statistics"""
    return jsonify({
        'success': True,
        'stats': {
            'total_nodes': len(hospital_nav.nodes),
            'total_departments': len(hospital_nav.departments),
            'total_doctors': len(hospital_nav.doctors),
            'total_appointments': len(hospital_nav.appointments),
            'floors': 3,
            'emergency_available': True,
            'pharmacy_open': True,
            'cafeteria_open': True
        }
    })

@app.route('/api/hospital/quick-navigate/<destination>', methods=['GET'])
def quick_navigate(destination):
    """Quick navigation from main entrance to destination"""
    # Always start from main entrance (node_id: 1)
    start_id = 1
    
    # Find destination by name
    end_node = None
    for node in hospital_nav.nodes.values():
        if node.name.lower() == destination.lower():
            end_node = node
            break
    
    if not end_node:
        # Try department names
        for dept in hospital_nav.departments.values():
            if dept.name.lower() == destination.lower():
                # Find closest node to this department
                min_distance = float('inf')
                closest_node = None
                for node in hospital_nav.nodes.values():
                    if node.floor == dept.floor:
                        distance = math.sqrt((node.x - dept.x)**2 + (node.y - dept.y)**2)
                        if distance < min_distance:
                            min_distance = distance
                            closest_node = node
                if closest_node:
                    end_node = closest_node
                break
    
    if not end_node:
        return jsonify({'success': False, 'error': f'Destination "{destination}" not found'})
    
    path_result = hospital_nav.find_shortest_path(start_id, end_node.id)
    
    if 'error' in path_result:
        return jsonify({'success': False, 'error': path_result['error']})
    
    return jsonify({
        'success': True,
        'start': 'Main Entrance',
        'destination': destination,
        'navigation': path_result
    })

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': 'Resource not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

# ==================== MAIN ====================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🏥 HOSPITAL NAVIGATION SYSTEM")
    print("="*60)
    print(f"Backend Server Running...")
    print(f"Access the application at: http://localhost:5000")
    print(f"API Documentation available at: http://localhost:5000/api/hospital/stats")
    print("\nAvailable Pages:")
    print("  /              - Home Page")
    print("  /map           - Interactive Hospital Map")
    print("  /appointment   - Book Appointments")
    print("  /emergency     - Emergency Services")
    print("\nSample API Calls:")
    print("  GET  /api/hospital/departments")
    print("  GET  /api/hospital/doctors")
    print("  POST /api/navigation/path")
    print("  POST /api/appointment/book")
    print("="*60)
    
    # Create frontend directories if they don't exist
    os.makedirs('../frontend/css', exist_ok=True)
    os.makedirs('../frontend/js', exist_ok=True)
    os.makedirs('../frontend/images', exist_ok=True)
    
    app.run(debug=True, port=5000)