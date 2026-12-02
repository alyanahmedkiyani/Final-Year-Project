/* Test\frontend\script.js */

document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const analyzeBtn = document.getElementById('analyze-btn');
    const previewContainer = document.getElementById('preview-container');
    const imagePreview = document.getElementById('image-preview');
    const removeImgBtn = document.getElementById('remove-img');
    const resultsCard = document.getElementById('results-card');
    const placeholderContent = resultsCard.querySelector('.placeholder-content');
    const loadingState = document.getElementById('loading-state');
    const actualResults = document.getElementById('actual-results');

    // UI Result Elements
    const somNum = document.getElementById('som-num');
    const somStatus = document.getElementById('som-status');
    const somRec = document.getElementById('som-rec');
    const somConf = document.getElementById('som-conf');
    const progressCircle = document.getElementById('progress-circle');
    const errorState = document.getElementById('error-state');
    const errorMessage = document.getElementById('error-message');
    const logoutBtn = document.getElementById('logout-btn');
    const displayUser = document.getElementById('display-username');

    // New 70% Milestone Elements
    const healthScoreNum = document.getElementById('health-score-num');
    const soilTypeLabel = document.getElementById('soil-type');
    const impuritiesWarning = document.getElementById('impurities-warning');
    const impuritiesList = document.getElementById('impurities-list');

    // Camera Elements
    const openCameraBtn = document.getElementById('open-camera-btn');
    const cameraContainer = document.getElementById('camera-container');
    const cameraFeed = document.getElementById('camera-feed');
    const cameraCanvas = document.getElementById('camera-canvas');
    const captureBtn = document.getElementById('capture-btn');
    const closeCameraBtn = document.getElementById('close-camera-btn');
    let stream = null;

    // Display current user
    if (displayUser) {
        displayUser.innerText = localStorage.getItem('soil_username') || 'User';
    }

    // Logout logic
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            localStorage.removeItem('soil_token');
            localStorage.removeItem('soil_username');
            window.location.href = 'auth.html';
        });
    }

    let selectedFile = null;

    // --- Camera Logic ---
    openCameraBtn.addEventListener('click', async () => {
        try {
            stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
            cameraFeed.srcObject = stream;
            cameraContainer.classList.remove('hidden');
            dropZone.classList.add('hidden');
            previewContainer.classList.add('hidden');
        } catch (err) {
            alert('Camera access denied or not available.');
            console.error(err);
        }
    });

    closeCameraBtn.addEventListener('click', stopCamera);

    function stopCamera() {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            stream = null;
        }
        cameraContainer.classList.add('hidden');
        if (!selectedFile) {
            dropZone.classList.remove('hidden');
        } else {
            previewContainer.classList.remove('hidden');
        }
    }

    captureBtn.addEventListener('click', () => {
        cameraCanvas.width = cameraFeed.videoWidth;
        cameraCanvas.height = cameraFeed.videoHeight;
        const context = cameraCanvas.getContext('2d');
        context.drawImage(cameraFeed, 0, 0, cameraCanvas.width, cameraCanvas.height);
        
        // Convert canvas to Blob (File)
        cameraCanvas.toBlob((blob) => {
            const file = new File([blob], "camera_capture.jpg", { type: "image/jpeg" });
            handleFile(file);
            stopCamera();
        }, 'image/jpeg', 0.9);
    });

    // Handle File Selection
    dropZone.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', (e) => {
        handleFile(e.target.files[0]);
    });

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        handleFile(e.dataTransfer.files[0]);
    });

    function handleFile(file) {
        if (file && file.type.startsWith('image/')) {
            selectedFile = file;
            const reader = new FileReader();
            reader.onload = (e) => {
                imagePreview.src = e.target.result;
                previewContainer.classList.remove('hidden');
                dropZone.classList.add('hidden');
                analyzeBtn.disabled = false;
            };
            reader.readAsDataURL(file);
        }
    }

    removeImgBtn.addEventListener('click', () => {
        selectedFile = null;
        fileInput.value = '';
        previewContainer.classList.add('hidden');
        dropZone.classList.remove('hidden');
        analyzeBtn.disabled = true;
        resetResults();
    });

    function resetResults() {
        placeholderContent.classList.remove('hidden');
        loadingState.classList.add('hidden');
        actualResults.classList.add('hidden');
        errorState.classList.add('hidden');
    }

    // API Call
    analyzeBtn.addEventListener('click', async () => {
        if (!selectedFile) return;

        // Update UI state
        placeholderContent.classList.add('hidden');
        loadingState.classList.remove('hidden');
        actualResults.classList.add('hidden');
        errorState.classList.add('hidden');
        analyzeBtn.disabled = true;

        const formData = new FormData();
        formData.append('image', selectedFile);

        try {
            const response = await fetch('http://localhost:8000/estimate', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${localStorage.getItem('soil_token')}`
                },
                body: formData
            });

            if (response.status === 401) {
                alert('Session expired. Please login again.');
                localStorage.removeItem('soil_token');
                window.location.href = 'auth.html';
                return;
            }

            if (!response.ok) throw new Error('Analysis failed');

            const data = await response.json();

            if (data.error) {
                showError(data.message);
            } else {
                displayResults(data);
            }
        } catch (error) {
            alert('Error connecting to backend server. Make sure the FastAPI server is running at localhost:8000');
            resetResults();
        } finally {
            analyzeBtn.disabled = false;
        }
    });

    function showError(message) {
        loadingState.classList.add('hidden');
        errorState.classList.remove('hidden');
        errorMessage.innerText = message;
    }

    function displayResults(data) {
        loadingState.classList.add('hidden');
        actualResults.classList.remove('hidden');
        errorState.classList.add('hidden');

        // Animate numbers
        animateValue(somNum, 0, data.som_percentage, 1500, true);
        
        // Handle New Data: Health Score
        if (data.health_score !== undefined) {
            animateValue(healthScoreNum, 0, data.health_score, 1500, false);
        }

        // Handle New Data: Soil Type
        if (data.soil_type) {
            soilTypeLabel.innerText = data.soil_type;
        }

        // Handle New Data: Impurities
        if (data.impurities && data.impurities.length > 0) {
            impuritiesWarning.classList.remove('hidden');
            impuritiesList.innerHTML = '';
            data.impurities.forEach(imp => {
                const li = document.createElement('li');
                li.innerText = imp;
                impuritiesList.appendChild(li);
            });
        } else {
            impuritiesWarning.classList.add('hidden');
        }

        somStatus.innerText = data.status;
        somRec.innerText = data.recommendation;
        somConf.innerText = `${Math.round(data.confidence_score * 100)}%`;

        // Update Progress Circle (283 is full circumference)
        // Map 0-5% SOM to 0-283 stroke-dashoffset
        const percentageOfMax = data.som_percentage / 5;
        const offset = 283 - (283 * Math.min(1, percentageOfMax));
        progressCircle.style.strokeDashoffset = offset;
    }

    function animateValue(obj, start, end, duration, isFloat) {
        let startTimestamp = null;
        const step = (timestamp) => {
            if (!startTimestamp) startTimestamp = timestamp;
            const progress = Math.min((timestamp - startTimestamp) / duration, 1);
            let val = (progress * (end - start) + start);
            obj.innerHTML = isFloat ? val.toFixed(1) : Math.round(val);
            if (progress < 1) {
                window.requestAnimationFrame(step);
            }
        };
        window.requestAnimationFrame(step);
    }
});
