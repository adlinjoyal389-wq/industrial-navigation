class DecisionTree:
    def __init__(self, db):
        self.db = db
    
    def find_best_doctor(self, hospital_id, specialization=None):
        """
        Decision tree to find the best available doctor
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        # Level 1: Check doctors at specified hospital
        if hospital_id:
            query = "SELECT * FROM doctors WHERE hospital_id = ? AND available = 1"
            params = [hospital_id]
            
            if specialization:
                query += " AND specialization = ?"
                params.append(specialization)
            
            query += " ORDER BY rating DESC, experience DESC"
            cursor.execute(query, params)
            doctors = cursor.fetchall()
            
            if doctors:
                conn.close()
                return doctors[0]  # Return best available doctor
        
        # Level 2: If no doctor available, check other hospitals
        cursor.execute('''
            SELECT d.*, h.name as hospital_name 
            FROM doctors d
            JOIN hospitals h ON d.hospital_id = h.id
            WHERE d.available = 1
            ORDER BY d.rating DESC, d.experience DESC
        ''')
        all_doctors = cursor.fetchall()
        
        conn.close()
        
        if all_doctors:
            return all_doctors[0]  # Return best doctor overall
        return None
    
    def get_alternative_doctors(self, hospital_id, doctor_id=None):
        """
        Get alternative doctors if preferred doctor is not available
        """
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        query = '''
            SELECT d.*, h.name as hospital_name 
            FROM doctors d
            JOIN hospitals h ON d.hospital_id = h.id
            WHERE d.available = 1
        '''
        
        if doctor_id:
            query += " AND d.id != ?"
            params = [doctor_id]
        else:
            params = []
        
        query += " ORDER BY d.rating DESC, d.experience DESC LIMIT 3"
        
        cursor.execute(query, params)
        alternatives = cursor.fetchall()
        
        conn.close()
        return alternatives