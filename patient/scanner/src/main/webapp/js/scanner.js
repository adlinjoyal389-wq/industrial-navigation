let html5QrCode = null;

// Initialize scanner
function initializeScanner() {
    html5QrCode = new Html5Qrcode("qr-reader");
}

// Start scanner
function startScanner() {
    const config = { 
        fps: 10, 
        qrbox: { width: 250, height: 250 } 
    };
    
    html5QrCode.start(
        { facingMode: "environment" }, 
        config,
        onScanSuccess,
        onScanError
    ).catch(err => {
        console.error("Error starting scanner:", err);
        document.getElementById('scan-result').innerHTML = 
            'Error starting scanner. Please make sure you have granted camera permissions.';
    });
}

// Stop scanner
function stopScanner() {
    if (html5QrCode) {
        html5QrCode.stop().then(() => {
            console.log("Scanner stopped");
        }).catch(err => {
            console.error("Error stopping scanner:", err);
        });
    }
}

// Success callback
function onScanSuccess(decodedText, decodedResult) {
    // Display result
    const resultDiv = document.getElementById('scan-result');
    
    // Check if the scanned text is a URL
    if (isValidURL(decodedText)) {
        resultDiv.innerHTML = `
            <p><strong>QR Code Content:</strong> ${decodedText}</p>
            <p><strong>Type:</strong> URL</p>
            <a href="${decodedText}" target="_blank" class="url-link">Open Link</a>
        `;
        
        // Auto-open URL (optional - can be enabled/disabled)
        // window.open(decodedText, '_blank');
    } else {
        resultDiv.innerHTML = `
            <p><strong>QR Code Content:</strong> ${decodedText}</p>
            <p><strong>Type:</strong> Text</p>
        `;
    }
    
    // Optional: Send to server
    sendToServer(decodedText);
}

// Error callback
function onScanError(errorMessage) {
    console.log("Scan error:", errorMessage);
}

// Validate URL
function isValidURL(string) {
    try {
        new URL(string);
        return true;
    } catch (_) {
        return false;
    }
}

// Send scanned data to server (optional)
function sendToServer(data) {
    fetch('QRCodeServlet', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: 'qrData=' + encodeURIComponent(data)
    })
    .then(response => response.json())
    .then(data => {
        console.log('Success:', data);
    })
    .catch((error) => {
        console.error('Error:', error);
    });
}

// Event listeners
document.addEventListener('DOMContentLoaded', () => {
    initializeScanner();
    
    document.getElementById('start-scan').addEventListener('click', startScanner);
    document.getElementById('stop-scan').addEventListener('click', stopScanner);
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (html5QrCode && html5QrCode.isScanning) {
        stopScanner();
    }
});