document.addEventListener('DOMContentLoaded', function() {
    // Load hospitals on page load
    loadHospitals();
    
    // Load recent appointments
    displayRecentAppointments();
    
    // Event listeners
    document.getElementById('find-doctor-btn').addEventListener('click', findBestDoctor);
    document.getElementById('confirm-booking-btn').addEventListener('click', confirmBooking);
    
    // Rating stars functionality
    setupRatingStars();
});

function loadHospitals() {
    fetch('/hospitals')
        .then(response => response.text())
        .then(html => {
            // Extract hospital options from the page
            const hospitalSelect = document.getElementById('hospital');
            if (hospitalSelect) {
                // This would normally be populated from an API
                // For demo, we'll add sample options
                const hospitals = [
                    {id: 1, name: 'City General Hospital'},
                    {id: 2, name: 'St. Mary\'s Medical Center'},
                    {id: 3, name: 'Community Health Clinic'}
                ];
                
                hospitals.forEach(hospital => {
                    const option = document.createElement('option');
                    option.value = hospital.id;
                    option.textContent = hospital.name;
                    hospitalSelect.appendChild(option);
                });
            }
        });
}

function findBestDoctor() {
    const hospitalId = document.getElementById('hospital').value;
    const specialization = document.getElementById('specialization').value;
    
    if (!hospitalId) {
        alert('Please select a hospital');
        return;
    }
    
    showLoading();
    
    fetch('/find_doctor', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            hospital_id: hospitalId,
            specialization: specialization
        })
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        
        if (data.success) {
            displayDoctorSuggestion(data.doctor);
            loadAlternatives(hospitalId, data.doctor.id);
        } else {
            alert(data.message);
        }
    });
}

function displayDoctorSuggestion(doctor) {
    const suggestionDiv = document.getElementById('doctor-suggestion');
    const doctorDetails = document.getElementById('doctor-details');
    
    doctorDetails.innerHTML = `
        <h4>${doctor.name}</h4>
        <p><strong>Specialization:</strong> ${doctor.specialization}</p>
        <p><strong>Rating:</strong> ${doctor.rating.toFixed(1)}/5.0</p>
        <p><strong>Experience:</strong> ${doctor.experience} years</p>
        <div class="rating-stars" data-doctor-id="${doctor.id}">
            <span class="star" data-rating="1">★</span>
            <span class="star" data-rating="2">★</span>
            <span class="star" data-rating="3">★</span>
            <span class="star" data-rating="4">★</span>
            <span class="star" data-rating="5">★</span>
        </div>
    `;
    
    // Store doctor info for booking
    suggestionDiv.dataset.doctorId = doctor.id;
    suggestionDiv.dataset.doctorName = doctor.name;
    suggestionDiv.dataset.hospitalId = doctor.hospital_id;
    
    suggestionDiv.classList.remove('hidden');
    document.getElementById('booking-details').classList.remove('hidden');
    
    // Setup rating for this doctor
    setupRatingStars();
}

function loadAlternatives(hospitalId, currentDoctorId) {
    fetch('/get_alternatives', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            hospital_id: hospitalId,
            doctor_id: currentDoctorId
        })
    })
    .then(response => response.json())
    .then(data => {
        const alternativesList = document.getElementById('alternatives-list');
        
        if (data.alternatives.length > 0) {
            alternativesList.innerHTML = data.alternatives.map(alt => `
                <div class="doctor-card alternative" onclick="selectAlternativeDoctor(${alt.id}, '${alt.name}', ${alt.hospital_id})">
                    <h5>${alt.name}</h5>
                    <p>${alt.specialization} - ${alt.hospital}</p>
                    <p>Rating: ${alt.rating.toFixed(1)}/5.0 (${alt.experience} years exp)</p>
                </div>
            `).join('');
        } else {
            alternativesList.innerHTML = '<p>No alternative doctors available</p>';
        }
    });
}

function selectAlternativeDoctor(doctorId, doctorName, hospitalId) {
    const suggestionDiv = document.getElementById('doctor-suggestion');
    suggestionDiv.dataset.doctorId = doctorId;
    suggestionDiv.dataset.doctorName = doctorName;
    suggestionDiv.dataset.hospitalId = hospitalId;
    
    alert(`Selected ${doctorName} as your doctor`);
}

function confirmBooking() {
    const suggestionDiv = document.getElementById('doctor-suggestion');
    const date = document.getElementById('appointment-date').value;
    const time = document.getElementById('appointment-time').value;
    
    if (!date || !time) {
        alert('Please select appointment date and time');
        return;
    }
    
    const appointmentData = {
        patient_name: document.getElementById('patient-name').value,
        patient_phone: document.getElementById('patient-phone').value,
        patient_email: document.getElementById('patient-email').value,
        hospital_id: suggestionDiv.dataset.hospitalId,
        doctor_id: suggestionDiv.dataset.doctorId,
        doctor_name: suggestionDiv.dataset.doctorName,
        hospital_name: document.getElementById('hospital').selectedOptions[0].text,
        appointment_date: date,
        appointment_time: time
    };
    
    showLoading();
    
    fetch('/book_appointment', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(appointmentData)
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        
        if (data.success) {
            alert('Appointment booked successfully!');
            addToRecentAppointments(appointmentData);
            resetForm();
        } else {
            alert('Error: ' + data.message);
        }
    });
}

function addToRecentAppointments(appointment) {
    const appointmentsList = document.getElementById('appointments-list');
    const appointmentElement = document.createElement('div');
    appointmentElement.className = 'appointment-item';
    appointmentElement.innerHTML = `
        <strong>${appointment.patient_name}</strong> - Dr. ${appointment.doctor_name}<br>
        ${appointment.hospital_name} - ${appointment.appointment_date} at ${appointment.appointment_time}
    `;
    
    appointmentsList.insertBefore(appointmentElement, appointmentsList.firstChild);
    
    // Keep only last 5 appointments
    while (appointmentsList.children.length > 5) {
        appointmentsList.removeChild(appointmentsList.lastChild);
    }
}

function displayRecentAppointments() {
    // Load from session (would normally be from server)
    // For demo, we'll show sample
    const appointmentsList = document.getElementById('appointments-list');
    if (appointmentsList) {
        appointmentsList.innerHTML = `
            <div class="appointment-item">
                <strong>John Doe</strong> - Dr. Sarah Johnson<br>
                City General Hospital - Tomorrow at 10:00 AM
            </div>
        `;
    }
}

function setupRatingStars() {
    document.querySelectorAll('.rating-stars').forEach(container => {
        const stars = container.querySelectorAll('.star');
        
        stars.forEach(star => {
            star.addEventListener('click', function() {
                const rating = this.dataset.rating;
                const doctorId = container.dataset.doctorId;
                const hospitalId = container.dataset.hospitalId;
                
                if (doctorId) {
                    rateDoctor(doctorId, rating);
                } else if (hospitalId) {
                    rateHospital(hospitalId, rating);
                }
                
                // Highlight stars
                stars.forEach(s => {
                    s.classList.toggle('active', s.dataset.rating <= rating);
                });
            });
        });
    });
}

function rateDoctor(doctorId, rating) {
    fetch('/rate_doctor', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            doctor_id: doctorId,
            rating: rating
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('Thank you for rating this doctor!');
        }
    });
}

function rateHospital(hospitalId, rating) {
    fetch('/rate_hospital', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            hospital_id: hospitalId,
            rating: rating
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('Thank you for rating this hospital!');
        }
    });
}

function showLoading() {
    const btn = document.getElementById('find-doctor-btn');
    btn.innerHTML = '<span class="loading"></span> Finding...';
    btn.disabled = true;
}

function hideLoading() {
    const btn = document.getElementById('find-doctor-btn');
    btn.innerHTML = 'Find Best Doctor';
    btn.disabled = false;
}

function resetForm() {
    document.getElementById('appointment-form').reset();
    document.getElementById('doctor-suggestion').classList.add('hidden');
    document.getElementById('booking-details').classList.add('hidden');
}