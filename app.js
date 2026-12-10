// PlantAI BioDiagnostic — Complete Frontend JavaScript
// FastAPI + Keras CNN + JWT Authentication

const API_BASE = window.location.origin;

// =============================================
// SAMPLE SPECIMENS
// =============================================

const SAMPLES = [
    { label: 'Tomato Late Blight', crop: 'Solanaceae', url: 'https://images.unsplash.com/photo-1592150621744-aca64f48394a?auto=format&fit=crop&q=80&w=600' },
    { label: 'Citrus Greening HLB', crop: 'Rutaceae', url: 'https://images.unsplash.com/photo-1611080626919-7cf5a9dbab5b?auto=format&fit=crop&q=80&w=600' },
    { label: 'Mango Anthracnose', crop: 'Anacardiaceae', url: 'https://images.unsplash.com/photo-1596755094514-f87e34085b2c?auto=format&fit=crop&q=80&w=600' },
    { label: 'Banana Sigatoka Spot', crop: 'Musaceae', url: 'https://images.unsplash.com/photo-1530836369250-ef72a3f5cda8?auto=format&fit=crop&q=80&w=600' },
    { label: 'Apple Scab Foliage', crop: 'Rosaceae', url: 'https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?auto=format&fit=crop&q=80&w=600' },
    { label: 'Grape Black Rot', crop: 'Vitaceae', url: 'https://images.unsplash.com/photo-1518531933037-91b2f5f229cc?auto=format&fit=crop&q=80&w=600' }
];

// =============================================
// APPLICATION STATE
// =============================================

let scanState = 'idle';
let selectedFile = null;
let previewSrc = null;
let mediaStream = null;
let isAnalyzing = false;
let authToken = sessionStorage.getItem('plantai_token');

// =============================================
// DOM HELPERS
// =============================================

const $ = (id) => document.getElementById(id);

const show = (element) => {
    if (element) element.classList.remove('hidden');
};

const hide = (element) => {
    if (element) element.classList.add('hidden');
};

const toggle = (element, condition) => {
    if (condition) show(element);
    else hide(element);
};

const el = {
    backendStatus: $('backendStatus'),
    errorBanner: $('errorBanner'),
    errorText: $('errorText'),

    btnReset: $('btnReset'),
    btnUpload: $('btnUpload'),
    fileInput: $('fileInput'),
    btnCamera: $('btnCamera'),
    btnCapture: $('btnCapture'),

    viewport: $('viewport'),
    dropzone: $('dropzone'),
    cameraView: $('cameraView'),
    previewView: $('previewView'),
    previewImg: $('previewImg'),
    videoEl: $('videoEl'),
    scanOverlay: $('scanOverlay'),

    samplesGrid: $('samplesGrid'),
    analyzeWrap: $('analyzeWrap'),
    btnAnalyze: $('btnAnalyze'),
    analyzeIcon: $('analyzeIcon'),
    analyzeText: $('analyzeText'),

    resultPlaceholder: $('resultPlaceholder'),
    resultScanning: $('resultScanning'),
    resultContainer: $('resultContainer'),
    lowConfCard: $('lowConfCard'),
    highConfCard: $('highConfCard'),

    lowConfMsg: $('lowConfMsg'),
    llamaFallbackCard: $('llamaFallbackCard'),
    llamaFallbackTitle: $('llamaFallbackTitle'),
    llamaFallbackMessage: $('llamaFallbackMessage'),
    llamaFallbackEvidence: $('llamaFallbackEvidence'),
    llamaFallbackNextSteps: $('llamaFallbackNextSteps'),
    lowConfScore: $('lowConfScore'),
    tagPlant: $('tagPlant'),
    tagLatency: $('tagLatency'),
    diseaseName: $('diseaseName'),
    sciName: $('sciName'),
    statusChip: $('statusChip'),
    severityChip: $('severityChip'),
    confVal: $('confVal'),
    confBar: $('confBar'),
    top3Block: $('top3Block'),
    top3List: $('top3List'),
    gradcamBlock: $('gradcamBlock'),
    gradcamOriginal: $('gradcamOriginal'),
    gradcamHeatmap: $('gradcamHeatmap'),
    descBlock: $('descBlock'),
    descText: $('descText'),
    symptomsBlock: $('symptomsBlock'),
    symptomsList: $('symptomsList'),
    causesBlock: $('causesBlock'),
    causesList: $('causesList'),
    organicBlock: $('organicBlock'),
    organicText: $('organicText'),
    chemicalBlock: $('chemicalBlock'),
    chemicalText: $('chemicalText')
};

function showError(message) {
    if (el.errorText) {
        el.errorText.textContent = message;
    }
    show(el.errorBanner);
}

function clearError() {
    hide(el.errorBanner);
}

function valueOr(value, fallback) {
    return value === undefined || value === null ?
        fallback :
        value;
}

// =============================================
// AUTHENTICATION ELEMENTS
// =============================================

const authSection = $('authSection');
const loginForm = $('loginForm');
const registerForm = $('registerForm');
const authMessage = $('authMessage');

const showRegisterBtn = $('showRegister');
const showLoginBtn = $('showLogin');

const heroBanner = document.querySelector('.hero-banner');
const workspace = document.querySelector('.workspace');
const siteFooter = document.querySelector('.site-footer');

function showScanner() {
    hide(authSection);
    show(heroBanner);
    show(workspace);
    show(siteFooter);
}

function showAuthentication() {
    show(authSection);
    hide(heroBanner);
    hide(workspace);
    hide(siteFooter);
}

function setAuthMessage(message, isError) {
    if (!authMessage) return;

    authMessage.textContent = message;
    authMessage.style.color = isError ?
        '#f87171' :
        '#10b981';
}

// =============================================
// SWITCH LOGIN / REGISTER
// =============================================

if (showRegisterBtn) {
    showRegisterBtn.addEventListener('click', function() {
        hide(loginForm);
        show(registerForm);
        setAuthMessage('', false);
    });
}

if (showLoginBtn) {
    showLoginBtn.addEventListener('click', function() {
        hide(registerForm);
        show(loginForm);
        setAuthMessage('', false);
    });
}

// =============================================
// USER REGISTRATION
// =============================================

if (registerForm) {
    registerForm.addEventListener('submit', async function(event) {
        event.preventDefault();

        setAuthMessage('Creating your account...', false);

        try {
            const response = await fetch(
                API_BASE + '/auth/register', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        name: $('registerName').value.trim(),
                        email: $('registerEmail').value.trim(),
                        password: $('registerPassword').value
                    })
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail || 'Registration failed.'
                );
            }

            registerForm.reset();

            hide(registerForm);
            show(loginForm);

            setAuthMessage(
                'Account created successfully. Please log in.',
                false
            );

        } catch (error) {
            setAuthMessage(
                error.message || 'Could not create account.',
                true
            );
        }
    });
}

// =============================================
// USER LOGIN
// =============================================

if (loginForm) {
    loginForm.addEventListener('submit', async function(event) {
        event.preventDefault();

        const submitButton = loginForm.querySelector('button[type="submit"]');
        const email = $('loginEmail')?.value.trim() || '';
        const password = $('loginPassword')?.value || '';

        if (!email || !password) {
            setAuthMessage('Enter both your email address and password.', true);
            return;
        }

        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = 'Signing in…';
        }
        setAuthMessage('Signing in securely…', false);

        try {
            const response = await fetch(API_BASE + '/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password }),
                cache: 'no-store'
            });

            const data = await response.json().catch(() => ({}));

            if (!response.ok) {
                const detail = Array.isArray(data.detail)
                    ? data.detail.map(item => item.msg || 'Invalid input').join(', ')
                    : data.detail;
                throw new Error(detail || `Login failed (HTTP ${response.status}).`);
            }

            if (!data.access_token) {
                throw new Error('The server accepted the login but did not return an access token. Please try again.');
            }

            // Verify the returned token before changing the visible application state.
            const previousToken = authToken;
            authToken = data.access_token;

            const profileResponse = await fetch(API_BASE + '/auth/me', {
                headers: { Authorization: 'Bearer ' + authToken },
                cache: 'no-store'
            });

            if (!profileResponse.ok) {
                authToken = previousToken;
                throw new Error('Login succeeded, but the session could not be verified. Please try again.');
            }

            const profile = await profileResponse.json();
            currentUser = profile;

            sessionStorage.setItem('plantai_token', authToken);
            loginForm.reset();
            clearError();
            setAuthMessage('', false);

            // Use the authenticated app's page router, then reveal the dashboard.
            showScanner();
            openPlantAIPage('dashboard');

            console.info('PlantAI login and session verification successful.');
        } catch (error) {
            console.error('PlantAI login failed:', error);
            setAuthMessage(error.message || 'Unable to sign in. Please try again.', true);
        } finally {
            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = 'Login';
            }
        }
    });
}

// =============================================
// VERIFY EXISTING LOGIN SESSION
// =============================================

async function verifySession() {
    if (!authToken) {
        showAuthentication();
        return;
    }

    try {
        const response = await fetch(
            API_BASE + '/auth/me', {
                headers: {
                    'Authorization': 'Bearer ' + authToken
                }
            }
        );

        if (!response.ok) {
            throw new Error('Session expired.');
        }

        showScanner();

    } catch (error) {
        sessionStorage.removeItem('plantai_token');

        authToken = null;

        showAuthentication();
    }
}

// =============================================
// BACKEND HEALTH CHECK
// =============================================

async function checkBackendHealth() {
    try {
        const response = await fetch(
            API_BASE + '/health'
        );
        console.log("Health API response:", response.status);

        if (!response.ok) {
            throw new Error('Health check failed.');
        }

        const data = await response.json();
        console.log("Health API data:", data);

        if (el.backendStatus) {
            el.backendStatus.classList.add('online');

            const statusText =
                el.backendStatus.querySelector('.status-text');

            if (statusText) {
                statusText.textContent = 'Keras CNN Engine Active';
            }
        }

        return data;

    } catch (error) {
        if (el.backendStatus) {
            el.backendStatus.classList.remove('online');

            const statusText =
                el.backendStatus.querySelector('.status-text');

            if (statusText) {
                statusText.textContent = 'Backend Offline';
            }
        }

        return null;
    }
}

// =============================================
// BUILD SAMPLE IMAGE GRID
// =============================================

function buildSamples() {
    if (!el.samplesGrid) return;

    el.samplesGrid.innerHTML = '';

    SAMPLES.forEach(function(sample) {
        const button = document.createElement('button');

        button.className = 'sample-btn';
        button.type = 'button';

        const image = document.createElement('img');

        image.src = sample.url;
        image.alt = sample.label;
        image.loading = 'lazy';

        const overlay = document.createElement('div');
        overlay.className = 'sample-overlay';

        const name = document.createElement('span');

        name.className = 's-name';
        name.textContent = sample.label;

        const crop = document.createElement('span');

        crop.className = 's-crop';
        crop.textContent = sample.crop;

        overlay.appendChild(name);
        overlay.appendChild(crop);

        button.appendChild(image);
        button.appendChild(overlay);

        button.addEventListener('click', function() {
            handleSelectSample(sample);
        });

        el.samplesGrid.appendChild(button);
    });
}

// =============================================
// FILE UPLOAD
// =============================================

if (el.fileInput) {
    el.fileInput.addEventListener('change', function(event) {

        const files = event.target.files;

        const file = files && files.length ?
            files[0] :
            null;

        if (file) {
            if (
                file.type &&
                file.type.indexOf('image/') === 0
            ) {
                handleFileSelected(file);
            } else {
                showError(
                    'Please select a valid image file (JPG, PNG or WebP).'
                );
            }
        }

        event.target.value = '';
    });
}

// =============================================
// DRAG AND DROP
// =============================================

if (el.viewport) {

    ['dragenter', 'dragover'].forEach(function(eventName) {

        el.viewport.addEventListener(eventName, function(event) {

            event.preventDefault();
            event.stopPropagation();

            if (el.dropzone) {
                el.dropzone.classList.add('dragover');
            }
        });
    });

    ['dragleave', 'drop'].forEach(function(eventName) {

        el.viewport.addEventListener(eventName, function(event) {

            event.preventDefault();
            event.stopPropagation();

            if (el.dropzone) {
                el.dropzone.classList.remove('dragover');
            }
        });
    });

    el.viewport.addEventListener('drop', function(event) {

        const transfer = event.dataTransfer;

        const files = transfer && transfer.files;

        if (files && files.length) {

            const file = files[0];

            if (
                file.type &&
                file.type.indexOf('image/') === 0
            ) {
                handleFileSelected(file);
            } else {
                showError(
                    'Please upload a valid image file (JPG, PNG, WebP).'
                );
            }
        }
    });
}

// =============================================
// HANDLE SELECTED FILE
// =============================================

function handleFileSelected(file) {

    stopCamera();

    selectedFile = file;

    previewSrc = URL.createObjectURL(file);

    setPreviewImage(previewSrc);

    setScanState('ready');

    clearError();

    runDiagnosis();
}

// =============================================
// SAMPLE IMAGE SELECTION
// =============================================

async function handleSelectSample(sample) {

    stopCamera();

    clearError();

    previewSrc = sample.url;

    setPreviewImage(sample.url);

    setScanState('scanning');

    try {

        selectedFile = await urlToFile(
            sample.url,
            sample.label.toLowerCase().replace(/\s+/g, '_') + '_leaf.jpg'
        );

        setScanState('ready');

        runDiagnosis();

    } catch (error) {

        console.error('Sample image error:', error);

        showError(
            'Unable to load this sample image. Please upload a leaf image instead.'
        );

        setScanState('idle');
    }
}

// =============================================
// CONVERT IMAGE URL TO FILE
// =============================================

async function urlToFile(source, filename) {

    const response = await fetch(source);

    if (!response.ok) {
        throw new Error(
            'Sample image download failed: HTTP ' + response.status
        );
    }

    const blob = await response.blob();

    if (!blob ||
        blob.size === 0 ||
        blob.type.indexOf('image/') !== 0
    ) {
        throw new Error(
            'The sample URL did not return a valid image.'
        );
    }

    return new File(
        [blob],
        filename || 'leaf_specimen.jpg', { type: blob.type }
    );
}

// =============================================
// CAMERA
// =============================================

if (el.btnCamera) {
    el.btnCamera.addEventListener('click', startCamera);
}

if (el.btnCapture) {
    el.btnCapture.addEventListener('click', capturePhoto);
}

async function startCamera() {

    try {

        clearError();

        if (!navigator.mediaDevices ||
            !navigator.mediaDevices.getUserMedia
        ) {
            throw new Error(
                'Camera is not available in this browser.'
            );
        }

        mediaStream = await navigator.mediaDevices.getUserMedia({

            video: {
                facingMode: 'environment',
                width: 640,
                height: 480
            }

        });

        el.videoEl.srcObject = mediaStream;

        hide(el.dropzone);
        hide(el.previewView);
        show(el.cameraView);

    } catch (error) {

        showError(
            'Camera access unavailable. Please select an image file from your device.'
        );
    }
}

function stopCamera() {

    if (mediaStream) {

        mediaStream.getTracks().forEach(function(track) {
            track.stop();
        });

        mediaStream = null;
    }

    if (el.videoEl) {
        el.videoEl.srcObject = null;
    }

    hide(el.cameraView);
}

function capturePhoto() {

    if (!mediaStream || !el.videoEl) return;

    const video = el.videoEl;

    const canvas = document.createElement('canvas');

    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;

    const context = canvas.getContext('2d');

    context.drawImage(
        video,
        0,
        0,
        canvas.width,
        canvas.height
    );

    canvas.toBlob(function(blob) {

        if (!blob) {

            showError(
                'Could not capture the image. Please try again.'
            );

            return;
        }

        selectedFile = new File(
            [blob],
            'camera_capture.jpg', { type: 'image/jpeg' }
        );

        previewSrc = URL.createObjectURL(selectedFile);

        stopCamera();

        setPreviewImage(previewSrc);

        setScanState('ready');

    }, 'image/jpeg', 0.9);
}

// =============================================
// RESET SCANNER
// =============================================

if (el.btnReset) {
    el.btnReset.addEventListener('click', resetAll);
}

function resetAll() {

    stopCamera();

    selectedFile = null;

    if (
        previewSrc &&
        previewSrc.indexOf('blob:') === 0
    ) {
        URL.revokeObjectURL(previewSrc);
    }

    previewSrc = null;

    isAnalyzing = false;

    setScanState('idle');

    clearError();
}

// =============================================
// SCAN STATE MACHINE
// =============================================

function setScanState(state) {

    scanState = state;

    if (state === 'idle') {

        hide(el.cameraView);
        hide(el.previewView);

        show(el.dropzone);

        hide(el.analyzeWrap);
        hide(el.btnReset);

        setResultPanel('idle');

    } else if (state === 'ready') {

        show(el.previewView);

        hide(el.dropzone);
        hide(el.cameraView);
        hide(el.scanOverlay);

        show(el.analyzeWrap);
        show(el.btnReset);

        if (el.analyzeIcon) {
            el.analyzeIcon.textContent = '✨';
        }

        if (el.analyzeText) {
            el.analyzeText.textContent =
                'Analyze Leaf Specimen with AI';
        }

        if (el.btnAnalyze) {
            el.btnAnalyze.disabled = false;
        }

        setResultPanel('idle');

    } else if (state === 'scanning') {

        show(el.previewView);

        hide(el.dropzone);

        show(el.scanOverlay);

        if (el.analyzeIcon) {
            el.analyzeIcon.textContent = '⏳';
        }

        if (el.analyzeText) {
            el.analyzeText.textContent =
                'Analyzing Specimen with AI...';
        }

        if (el.btnAnalyze) {
            el.btnAnalyze.disabled = true;
        }

        setResultPanel('scanning');

    } else if (state === 'done') {

        hide(el.scanOverlay);

        if (el.analyzeIcon) {
            el.analyzeIcon.textContent = '✓';
        }

        if (el.analyzeText) {
            el.analyzeText.textContent =
                'Re-Analyze Specimen';
        }

        if (el.btnAnalyze) {
            el.btnAnalyze.disabled = false;
        }

        show(el.btnReset);
    }
}

// =============================================
// RESULT PANEL
// =============================================

function setResultPanel(mode) {

    toggle(
        el.resultPlaceholder,
        mode === 'idle'
    );

    toggle(
        el.resultScanning,
        mode === 'scanning'
    );

    toggle(
        el.resultContainer,
        mode === 'results'
    );
}

function setPreviewImage(source) {

    if (el.previewImg) {
        el.previewImg.src = source;
    }

    show(el.previewView);

    hide(el.dropzone);
    hide(el.cameraView);
}

// =============================================
// ANALYZE BUTTON
// =============================================

if (el.btnAnalyze) {
    el.btnAnalyze.addEventListener('click', runDiagnosis);
}

async function runDiagnosis() {

    if (!previewSrc || isAnalyzing) return;

    if (!authToken) {

        showAuthentication();

        showError(
            'Please log in before scanning.'
        );

        return;
    }

    isAnalyzing = true;

    setScanState('scanning');

    clearError();

    try {

        let file = selectedFile;

        if (!file && previewSrc) {

            file = await urlToFile(
                previewSrc,
                'leaf_specimen.jpg'
            );
        }

        if (!file) {
            throw new Error('No image available.');
        }

        const result = await predictApi(file);

        console.log(
            'PLANTAI API RESPONSE:',
            result
        );

        renderResult(result);

        setScanState('done');

        setResultPanel('results');

    } catch (error) {

        console.error(
            'Diagnosis error:',
            error
        );

        showError(
            error.message ||
            'Diagnostic analysis failed. Please try again.'
        );

        if (authToken) {
            setScanState('ready');
        }

    } finally {

        isAnalyzing = false;
    }
}

// =============================================
// PREDICTION API WITH JWT AUTHENTICATION
// =============================================

async function predictApi(file) {
    const form = new FormData();

    form.append('file', file, file.name || 'leaf_specimen.jpg');

    const res = await authenticatedFetch(
        `/predict`, {
            method: 'POST',
            body: form
        }
    );

    if (!res.ok) {
        const err = await res.json().catch(() => ({
            detail: res.statusText
        }));

        throw new Error(err.detail || 'Server error');
    }

    return res.json();
}



// =============================================
// RENDER DIAGNOSIS RESULTS
// =============================================

function renderResult(data) {

    if (!data) {

        showError(
            'The server returned an empty diagnosis.'
        );

        return;
    }

    const confidence = valueOr(
        data.confidence_score,
        0
    );

    // Show the Llama second opinion separately from the CNN score.
    if (el.llamaFallbackCard) {
        const fallback = data.llama_fallback;
        toggle(el.llamaFallbackCard, Boolean(fallback));
        if (fallback) {
            const identified = fallback.status === 'identified';
            if (el.llamaFallbackTitle) {
                el.llamaFallbackTitle.textContent = identified
                    ? 'Possible condition identified by Llama Vision'
                    : fallback.status === 'unavailable'
                        ? 'Llama Vision is unavailable'
                        : 'Llama Vision could not identify the condition';
            }
            if (el.llamaFallbackMessage) {
                el.llamaFallbackMessage.textContent = identified
                    ? 'Possible identification: ' + (fallback.disease_name || 'Unknown condition') +
                      ' (' + (fallback.plant_name || 'Plant not identified') + '). AI confidence: ' +
                      (fallback.confidence || 'low') + '.'
                    : (fallback.message || 'The image needs a closer expert review.');
            }
            const listHtml = (items, title) => {
                const safe = (items || []).map(item => '<li>' + communityEscapeHtml(String(item)) + '</li>').join('');
                return safe ? '<h4>' + title + '</h4><ul>' + safe + '</ul>' : '';
            };
            if (el.llamaFallbackEvidence) {
                el.llamaFallbackEvidence.innerHTML =
                    listHtml(fallback.visual_evidence, 'Visual observations') +
                    listHtml(fallback.differential_diagnoses, 'Other possibilities');
            }
            if (el.llamaFallbackNextSteps) {
                el.llamaFallbackNextSteps.innerHTML =
                    listHtml(fallback.next_steps, 'Suggested field checks');
            }
        }
    }

    // LOW CONFIDENCE OR INVALID IMAGE

    if (
        data.status_code === 'INVALID_IMAGE' ||
        data.status_code === 'UNKNOWN_IMAGE' ||
        (!data.is_confident && data.status_code !== 'LLAMA_FALLBACK')
    ) {

        hide(el.highConfCard);

        show(el.lowConfCard);

        if (el.lowConfMsg) {

            el.lowConfMsg.textContent =
                data.message ||
                'Disease could not be identified confidently. Please upload a clear plant leaf image.';
        }

        if (el.lowConfScore) {

            el.lowConfScore.textContent =
                String(confidence);
        }

        return;
    }

    // HIGH CONFIDENCE RESULT

    hide(el.lowConfCard);

    show(el.highConfCard);

    if (el.highConfCard) {
        el.highConfCard.classList.add('fade-in');
    }

    // PLANT TAG

    if (el.tagPlant) {

        el.tagPlant.textContent =
            (data.plant_name || 'Unknown') +
            ' PATHOGEN DETECTED';
    }

    // INFERENCE TIME

    if (el.tagLatency) {

        el.tagLatency.textContent =
            'LATENCY: ' +
            valueOr(data.inference_time_ms, '-') +
            'ms';
    }

    // DISEASE NAME

    if (el.diseaseName) {

        el.diseaseName.textContent =
            data.disease_name || 'Unknown Disease';
    }

    // SCIENTIFIC NAME

    if (data.scientific_name && el.sciName) {

        el.sciName.textContent =
            data.scientific_name;

        show(el.sciName);

    } else {

        hide(el.sciName);
    }

    // STATUS

    const isHealthy =
        String(data.status || '').toLowerCase() === 'healthy';

    if (el.statusChip) {

        el.statusChip.textContent =
            data.status || 'Diseased';

        el.statusChip.className =
            'status-chip' +
            (isHealthy ? ' healthy' : '');
    }

    // SEVERITY

    if (data.severity && el.severityChip) {

        el.severityChip.textContent =
            'Severity: ' + data.severity;

        show(el.severityChip);

    } else {

        hide(el.severityChip);
    }

    // CONFIDENCE

    if (el.confVal) {

        el.confVal.textContent =
            confidence + '%';
    }

    if (el.confBar) {

        setTimeout(function() {

            el.confBar.style.width =
                confidence + '%';

        }, 80);
    }

    // TOP THREE PREDICTIONS

    if (
        Array.isArray(data.top3_predictions) &&
        data.top3_predictions.length &&
        el.top3List
    ) {

        el.top3List.innerHTML = '';

        const colors = [
            '#10b981',
            '#f59e0b',
            '#64748b'
        ];

        data.top3_predictions.forEach(function(
            prediction,
            index
        ) {

            const item =
                document.createElement('div');

            item.className = 'top3-item';

            const dot =
                document.createElement('span');

            dot.className = 'top3-dot';

            dot.style.background =
                colors[index] || '#64748b';

            const name =
                document.createElement('span');

            name.className = 'top3-name';

            name.textContent =
                prediction.class || 'Unknown';

            const score =
                document.createElement('span');

            score.className = 'top3-conf';

            score.textContent =
                valueOr(prediction.confidence, 0) + '%';

            item.appendChild(dot);
            item.appendChild(name);
            item.appendChild(score);

            el.top3List.appendChild(item);
        });

        show(el.top3Block);

    } else {

        hide(el.top3Block);
    }

    // GRAD-CAM

    if (
        data.gradcam_heatmap &&
        el.gradcamHeatmap &&
        el.gradcamOriginal
    ) {

        el.gradcamOriginal.src =
            previewSrc || '';

        el.gradcamHeatmap.src =
            data.gradcam_heatmap;

        show(el.gradcamBlock);

    } else {

        hide(el.gradcamBlock);
    }

    // DESCRIPTION

    if (data.description && el.descText) {

        el.descText.textContent =
            data.description;

        show(el.descBlock);

    } else {

        hide(el.descBlock);
    }

    // SYMPTOMS

    renderList(
        data.symptoms,
        el.symptomsList,
        el.symptomsBlock,
        'info-list rose-dots'
    );

    // CAUSES

    renderList(
        data.causes,
        el.causesList,
        el.causesBlock,
        'info-list amber-dots'
    );

    // ORGANIC TREATMENT

    if (
        Array.isArray(data.organic_treatment) &&
        data.organic_treatment.length &&
        el.organicText
    ) {

        el.organicText.textContent =
            data.organic_treatment[0];

        show(el.organicBlock);

    } else {

        hide(el.organicBlock);
    }

    // CHEMICAL TREATMENT

    if (
        Array.isArray(data.chemical_treatment) &&
        data.chemical_treatment.length &&
        el.chemicalText
    ) {

        el.chemicalText.textContent =
            data.chemical_treatment[0];

        show(el.chemicalBlock);

    } else {

        hide(el.chemicalBlock);
    }
}

// =============================================
// RENDER LISTS
// =============================================

function renderList(
    items,
    listElement,
    blockElement,
    className
) {

    if (
        Array.isArray(items) &&
        items.length &&
        listElement
    ) {

        listElement.innerHTML = '';

        items.forEach(function(item) {

            const li =
                document.createElement('li');

            li.textContent = item;

            listElement.appendChild(li);
        });

        listElement.className = className;

        show(blockElement);

    } else {

        hide(blockElement);
    }
}

// =============================================
// APPLICATION INITIALIZATION
// =============================================

async function initializePlantAI() {

    buildSamples();

    setScanState('idle');

    await checkBackendHealth();

    await verifySession();
}

initializePlantAI();
// =====================================================
// PLANTAI DASHBOARD + HISTORY + ANALYTICS INTEGRATION
// =====================================================

let currentUser = null;
let historyRecords = [];
let historyPage = 1;
const HISTORY_PAGE_SIZE = 10;

// DOM helper
function dashboardElement(id) {
    return document.getElementById(id);
}

// Authenticated API helper
async function authenticatedFetch(path, options = {}) {
    if (!authToken) {
        throw new Error("Please log in again.");
    }

    const headers = {
        ...(options.headers || {}),
        Authorization: "Bearer " + authToken
    };

    const response = await fetch(API_BASE + path, {
        ...options,
        headers
    });

    if (response.status === 401) {
        sessionStorage.removeItem("plantai_token");
        authToken = null;
        showAuthentication();
        throw new Error("Your session expired. Please log in again.");
    }

    if (!response.ok) {
        let message = "Request failed.";
        try {
            const data = await response.json();
            message = data.detail || message;
        } catch (_) {}
        throw new Error(message);
    }

    return response;
}

// Format date and time
function formatScanDate(value) {
    if (!value) return "Date unavailable";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Date unavailable";
    }

    return date.toLocaleString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit"
    });
}

// Safely create text elements
function createTextElement(tag, className, value) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    node.textContent = (value !== null && value !== undefined) ? value : "";
    return node;
}

// =====================================================
// PAGE NAVIGATION
// =====================================================

// Override original screen functions to support new layout.
function showAuthentication() {
    hide(dashboardElement("appNavigation"));
    hide(dashboardElement("dashboardPage"));
    hide(dashboardElement("historyPage"));
    hide(dashboardElement("analyticsPage"));
    hide(dashboardElement("profilePage"));
    hide(dashboardElement("scannerPage"));

    show(authSection);
}

function showScanner() {
    hide(authSection);
    show(dashboardElement("appNavigation"));

    openPlantAIPage("dashboard");
}

function openPlantAIPage(page) {
    const pages = {
        dashboard: "dashboardPage",
        scanner: "scannerPage",
        history: "historyPage",
        analytics: "analyticsPage",
        tracker: "trackerPage",
        profile: "profilePage",
        chatbot: "chatbotPage",
        manual: "manualPage",
        community: "communityPage",
        agrimap: "agriMapPage"
    };

    Object.values(pages).forEach(id => {
        hide(dashboardElement(id));
    });

    const target = pages[page];

    if (target) {
        const targetElement = dashboardElement(target);

        if (targetElement) {
            targetElement.classList.remove("hidden");
            targetElement.style.display = "block";
        }
    }

    document.querySelectorAll(".nav-item[data-page]").forEach(button => {
        button.classList.toggle(
            "active",
            button.dataset.page === page
        );
    });

    if (page === "dashboard") {
        loadDashboard();
    }

    if (page === "history") {
        historyPage = 1;
        loadHistory();
    }

    if (page === "analytics") {
        loadAnalytics();
    }

    if (page === "tracker") {
        loadTracker();
    }

    if (page === "profile") {
        loadProfile();
    }

    if (page === "chatbot") {
        loadChatConversations();
    }
    if (page === "community") {
        loadCommunityFeed();
    }
    if (page === "agrimap") {
        initializeAgriMap();
    }
}

// Navigation click handlers
document.querySelectorAll("[data-page]").forEach(button => {
    button.addEventListener("click", () => {
        openPlantAIPage(button.dataset.page);
    });
});

// Logout
const logoutButton = dashboardElement("logoutButton");

if (logoutButton) {
    logoutButton.addEventListener("click", () => {
        sessionStorage.removeItem("plantai_token");
        authToken = null;
        currentUser = null;
        resetAll();
        showAuthentication();
        setAuthMessage("You have been logged out.", false);
    });
}

// =====================================================
// LOAD DASHBOARD STATISTICS
// =====================================================

async function loadDashboard() {
    try {
        const [analyticsResponse, recentResponse] = await Promise.all([
            authenticatedFetch("/history/analytics"),
            authenticatedFetch("/history/recent?limit=5")
        ]);

        const analytics = await analyticsResponse.json();
        const recentData = await recentResponse.json();

        setDashboardValue("dashTotal", analytics.total_diagnoses);
        setDashboardValue("dashConfident", analytics.confident_diagnoses);
        setDashboardValue("dashInconclusive", analytics.inconclusive_diagnoses);

        const average = Number(analytics.average_confidence || 0);

        setDashboardValue("dashAverage", average.toFixed(1) + "%");

        renderRecentHistory(recentData.recent || []);
        renderDiseaseBars(
            analytics.disease_distribution || [],
            "dashboardDiseaseChart"
        );

    } catch (error) {
        console.error("Dashboard loading error:", error);
        setDashboardMessage("recentHistory", error.message);
    }
}

function setDashboardValue(id, value) {
    const element = dashboardElement(id);
    if (element) {
        element.textContent = (value !== null && value !== undefined) ? value : 0
    }
}

function setDashboardMessage(id, message) {
    const element = dashboardElement(id);
    if (element) {
        element.replaceChildren(
            createTextElement("p", "empty-state", message)
        );
    }
}

// =====================================================
// RECENTLY CHECKED
// =====================================================

function renderRecentHistory(records) {
    const container = dashboardElement("recentHistory");
    if (!container) return;

    container.replaceChildren();

    if (!records.length) {
        container.appendChild(
            createTextElement(
                "p",
                "empty-state",
                "No diagnoses recorded yet. Start by scanning a leaf."
            )
        );
        return;
    }

    records.forEach(record => {
        const row = document.createElement("div");
        row.className = "recent-history-row";

        const details = document.createElement("div");
        details.className = "recent-history-details";

        details.appendChild(
            createTextElement("strong", "", record.disease_name)
        );

        details.appendChild(
            createTextElement(
                "small",
                "",
                (record.plant_name || "Unknown plant") +
                " · " + formatScanDate(record.created_at)
            )
        );

        const confidence = createTextElement(
            "span",
            "history-confidence",
            Number(record.confidence_score || 0).toFixed(1) + "%");

        row.append(details, confidence);
        container.appendChild(row);
    });
}

// =====================================================
// DIAGNOSIS HISTORY
// =====================================================

async function loadHistory() {
    const container = dashboardElement("historyTable");
    if (!container) return;

    container.textContent = "Loading diagnosis history...";

    try {
        const response = await authenticatedFetch(
            "/history/?limit=200&offset=0"
        );

        const data = await response.json();
        historyRecords = data.history || [];

        renderHistoryTable();

    } catch (error) {
        container.textContent = error.message;
    }
}

function renderHistoryTable() {
    const container = dashboardElement("historyTable");
    if (!container) return;

    const searchInput = dashboardElement("historySearch");
    const fromInput = dashboardElement("historyFrom");
    const toInput = dashboardElement("historyTo");

    const search = searchInput ?
        searchInput.value.toLowerCase().trim() :
        "";

    const from = fromInput ? fromInput.value : "";
    const to = toInput ? toInput.value : "";

    const filtered = historyRecords.filter(record => {
        const text = (
            (record.plant_name || "") + " " +
            (record.disease_name || "") + " " +
            (record.filename || "")
        ).toLowerCase();

        const date = new Date(record.created_at);
        const dateKey = Number.isNaN(date.getTime()) ?
            "" : [
                date.getFullYear(),
                String(date.getMonth() + 1).padStart(2, "0"),
                String(date.getDate()).padStart(2, "0")
            ].join("-");

        return (
            text.includes(search) &&
            (!from || dateKey >= from) &&
            (!to || dateKey <= to)
        );
    });

    container.replaceChildren();

    if (!filtered.length) {
        container.appendChild(
            createTextElement(
                "p",
                "empty-state",
                "No matching diagnosis records found."
            )
        );

        updateHistoryPagination(0);
        return;
    }

    const totalPages = Math.ceil(
        filtered.length / HISTORY_PAGE_SIZE
    );

    historyPage = Math.min(historyPage, totalPages);

    const start = (historyPage - 1) * HISTORY_PAGE_SIZE;

    const pageRecords = filtered.slice(
        start,
        start + HISTORY_PAGE_SIZE
    );

    const table = document.createElement("table");
    table.className = "history-data-table";

    const thead = document.createElement("thead");
    const headerRow = document.createElement("tr");

    [
        "Plant",
        "Diagnosis",
        "Confidence",
        "Date & Time",
        "Status",
        "Actions"
    ].forEach(label => {
        headerRow.appendChild(createTextElement("th", "", label));
    });

    thead.appendChild(headerRow);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");

    pageRecords.forEach(record => {
        const tr = document.createElement("tr");

        const confidence =
            Number(record.confidence_score || 0).toFixed(1) + "%";

        const status = record.is_confident ?
            "Confident" :
            "Inconclusive";

        [
            record.plant_name || "Unknown",
            record.disease_name || "Unknown",
            confidence,
            formatScanDate(record.created_at),
            status
        ].forEach(value => {
            tr.appendChild(createTextElement("td", "", value));
        });

        const actions = document.createElement("td");
        actions.className = "history-actions";

        const pdfButton = createTextElement(
            "button",
            "history-action-btn",
            "PDF"
        );

        pdfButton.type = "button";
        pdfButton.addEventListener("click", () => {
            downloadDiagnosisPDF(record.id);
        });

        const trackButton = createTextElement(
            "button",
            "history-action-btn",
            "Track"
        );

        trackButton.type = "button";

        trackButton.addEventListener("click", async() => {
            trackButton.disabled = true;

            try {
                await authenticatedFetch(
                    `/tracker/start/${record.id}`, { method: "POST" }
                );

                alert("Plant tracking started successfully!");

                openPlantAIPage("tracker");

            } catch (error) {
                alert(error.message);

            } finally {
                trackButton.disabled = false;
            }
        });


        const deleteButton = createTextElement(
            "button",
            "history-action-btn delete-action",
            "Delete"
        );

        deleteButton.type = "button";
        deleteButton.addEventListener("click", () => {
            deleteDiagnosis(record.id);
        });

        actions.append(pdfButton, trackButton, deleteButton);
        tr.appendChild(actions);
        tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    container.appendChild(table);

    updateHistoryPagination(filtered.length);
}

function updateHistoryPagination(total) {
    const totalPages = Math.max(
        1,
        Math.ceil(total / HISTORY_PAGE_SIZE)
    );

    const info = dashboardElement("historyPageInfo");

    if (info) {
        info.textContent =
            `Page ${historyPage} of ${totalPages} · ${total} records`;
    }

    const previous = dashboardElement("historyPrevious");
    const next = dashboardElement("historyNext");

    if (previous) previous.disabled = historyPage <= 1;
    if (next) next.disabled = historyPage >= totalPages;
}

// History filters
["historySearch", "historyFrom", "historyTo"].forEach(id => {
    const input = dashboardElement(id);

    if (input) {
        input.addEventListener("input", () => {
            historyPage = 1;
            renderHistoryTable();
        });
    }
});

const clearFilters = dashboardElement("clearHistoryFilters");

if (clearFilters) {
    clearFilters.addEventListener("click", () => {
        ["historySearch", "historyFrom", "historyTo"].forEach(id => {
            const input = dashboardElement(id);
            if (input) input.value = "";
        });

        historyPage = 1;
        renderHistoryTable();
    });
}

const previousButton = dashboardElement("historyPrevious");

if (previousButton) {
    previousButton.addEventListener("click", () => {
        if (historyPage > 1) {
            historyPage--;
            renderHistoryTable();
        }
    });
}

const nextButton = dashboardElement("historyNext");

if (nextButton) {
    nextButton.addEventListener("click", () => {
        historyPage++;
        renderHistoryTable();
    });
}

// =====================================================
// DELETE HISTORY RECORD
// =====================================================

async function deleteDiagnosis(recordId) {
    if (!confirm("Delete this diagnosis record permanently?")) {
        return;
    }

    try {
        await authenticatedFetch(
            "/history/" + encodeURIComponent(recordId), { method: "DELETE" }
        );

        await loadHistory();
        await loadDashboard();

    } catch (error) {
        alert("Unable to delete record: " + error.message);
    }
}

// =====================================================
// PDF REPORT DOWNLOAD
// =====================================================

async function downloadDiagnosisPDF(recordId) {
    try {
        const response = await authenticatedFetch(
            "/reports/" + encodeURIComponent(recordId) + "/pdf"
        );

        const blob = await response.blob();

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        link.href = url;
        link.download = "PlantAI_Report_" + recordId + ".pdf";

        document.body.appendChild(link);
        link.click();
        link.remove();

        URL.revokeObjectURL(url);

    } catch (error) {
        alert("PDF download failed: " + error.message);
    }
}

// =====================================================
// ANALYTICS
// =====================================================

async function loadAnalytics() {
    try {
        const response = await authenticatedFetch(
            "/history/analytics"
        );

        const data = await response.json();

        setDashboardValue("analyticsTotal", data.total_diagnoses);
        setDashboardValue("analyticsConfident", data.confident_diagnoses);
        setDashboardValue("analyticsInconclusive", data.inconclusive_diagnoses);

        setDashboardValue(
            "analyticsAverage",
            Number(data.average_confidence || 0).toFixed(1) + "%");

        renderDiseaseBars(
            data.disease_distribution || [],
            "analyticsDiseaseChart"
        );

    } catch (error) {
        setDashboardMessage("analyticsDiseaseChart", error.message);
    }
}

function renderDiseaseBars(records, containerId) {
    const container = dashboardElement(containerId);
    if (!container) return;

    container.replaceChildren();

    if (!records.length) {
        container.appendChild(
            createTextElement(
                "p",
                "empty-state",
                "No disease statistics available yet."
            )
        );
        return;
    }

    const maximum = Math.max(
        ...records.map(item => Number(item.count || 0)),
        1
    );

    records.forEach(item => {
        const row = document.createElement("div");
        row.className = "disease-bar-row";

        const label = createTextElement(
            "span",
            "disease-bar-label",
            item.disease_name
        );

        const track = document.createElement("div");
        track.className = "disease-bar-track";

        const bar = document.createElement("div");
        bar.className = "disease-bar-fill";

        bar.style.width =
            (Number(item.count || 0) / maximum * 100) + "%";

        track.appendChild(bar);

        const count = createTextElement(
            "strong",
            "disease-bar-count",
            item.count
        );

        row.append(label, track, count);
        container.appendChild(row);
    });
}

// =====================================================
// PROFILE
// =====================================================


// =====================================================
// PROFILE
// =====================================================

function updateProfilePhotoDisplay(photo, name = "") {
    const preview = dashboardElement("profilePhotoPreview");
    const initials = dashboardElement("profilePhotoInitials");

    if (!preview || !initials) return;

    if (photo) {
        preview.src = photo.startsWith("data:") ? photo : photo + (photo.includes("?") ? "&" : "?") + "v=" + Date.now();
        preview.hidden = false;
        initials.hidden = true;
    } else {
        preview.removeAttribute("src");
        preview.hidden = true;
        initials.hidden = false;

        const firstLetters = name
            .trim()
            .split(/\s+/)
            .slice(0, 2)
            .map(part => part[0])
            .join("")
            .toUpperCase();

        initials.textContent = firstLetters || "?";
    }
}


async function loadProfile() {
    const container = dashboardElement("profileDetails");
    if (!container) return;
    container.textContent = "Loading profile...";

    try {
        const response = await authenticatedFetch("/auth/me");
        if (!response.ok) throw new Error("Could not load profile.");
        const user = await response.json();
        currentUser = user;
        updateProfilePhotoDisplay(user.profile_photo || "", user.name || "");
        container.replaceChildren();

        const details = document.createElement("div");
        details.className = "profile-account-summary";
        [
            ["Email Address", user.email],
            ["Account ID", user.id]
        ].forEach(([label, value]) => {
            const row = document.createElement("div");
            row.className = "profile-detail-row";
            row.append(
                createTextElement("span", "", label),
                createTextElement("strong", "", value)
            );
            details.appendChild(row);
        });

        const editCard = document.createElement("section");
        editCard.className = "profile-edit-card";
        editCard.innerHTML = `
            <div class="profile-edit-heading">
                <div>
                    <span class="profile-section-kicker">PERSONAL INFORMATION</span>
                    <h2>Edit profile</h2>
                    <p>Update the name shown on your PlantAI account.</p>
                </div>
                <span class="profile-edit-icon">✎</span>
            </div>
            <form id="profileEditForm" class="profile-edit-form">
                <label for="profileNameInput">Full name</label>
                <input id="profileNameInput" name="name" type="text" maxlength="100" required>
                <label for="profileDistrictInput">District</label>
                <input id="profileDistrictInput" name="district" type="text" maxlength="100" placeholder="e.g. Ballari">
                <label for="profileStateInput">State</label>
                <input id="profileStateInput" name="state" type="text" maxlength="100" placeholder="e.g. Karnataka">
                <p class="profile-form-hint">Adding your district and state helps nearby farmers find you. You can leave them blank.</p>
                <div class="profile-edit-actions">
                    <span id="profileEditStatus" role="status"></span>
                    <button type="submit" class="primary-btn" id="saveProfileBtn">Save changes</button>
                </div>
            </form>`;
        editCard.querySelector("#profileNameInput").value = user.name || "";
        editCard.querySelector("#profileDistrictInput").value = user.district || "";
        editCard.querySelector("#profileStateInput").value = user.state || "";
        container.append(details, editCard);

        editCard.querySelector("#profileEditForm").addEventListener("submit", async (event) => {
            event.preventDefault();
            const name = editCard.querySelector("#profileNameInput").value.trim();
            const district = editCard.querySelector("#profileDistrictInput").value.trim();
            const state = editCard.querySelector("#profileStateInput").value.trim();
            const status = editCard.querySelector("#profileEditStatus");
            const saveButton = editCard.querySelector("#saveProfileBtn");
            if (!name) { status.textContent = "Please enter your name."; return; }
            saveButton.disabled = true;
            status.textContent = "Saving...";
            try {
                const update = await authenticatedFetch("/auth/profile", {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ name, district, state })
                });
                const result = await update.json();
                if (!update.ok) throw new Error(result.detail || "Profile update failed.");
                currentUser = result.user;
                updateProfilePhotoDisplay(currentUser.profile_photo || "", currentUser.name);
                status.textContent = "Profile updated successfully.";
                await loadProfile();
            } catch (error) {
                status.textContent = error.message;
                saveButton.disabled = false;
            }
        });

    } catch (error) {
        container.textContent = error.message;
    }
}

// =====================================================
// PROFILE PHOTO UPLOAD
// =====================================================

const profilePhotoInput = dashboardElement("profilePhotoInput");
const uploadProfilePhotoBtn = dashboardElement("uploadProfilePhotoBtn");
const removeProfilePhotoBtn = dashboardElement("removeProfilePhotoBtn");
const profilePhotoStatus = dashboardElement("profilePhotoStatus");


if (uploadProfilePhotoBtn && profilePhotoInput) {

    uploadProfilePhotoBtn.addEventListener("click", () => {
        profilePhotoInput.click();
    });

    profilePhotoInput.addEventListener("change", async() => {

        const file = profilePhotoInput.files[0];

        if (!file) return;

        const allowedTypes = [
            "image/jpeg",
            "image/png",
            "image/webp"
        ];

        if (!allowedTypes.includes(file.type)) {
            profilePhotoStatus.textContent =
                "Please select a JPG, PNG or WEBP image.";

            profilePhotoInput.value = "";
            return;
        }

        if (file.size > 100 * 1024 * 1024) {
            profilePhotoStatus.textContent =
                "Image must not exceed 100 MB.";

            profilePhotoInput.value = "";
            return;
        }

        const formData = new FormData();
        formData.append("file", file);

        uploadProfilePhotoBtn.disabled = true;
        profilePhotoStatus.textContent = "Uploading photo...";

        try {
            const response = await authenticatedFetch(
                "/auth/profile-photo", {
                    method: "POST",
                    body: formData
                }
            );

            const data = await response.json();

            updateProfilePhotoDisplay(
                data.profile_photo,
                currentUser && currentUser.name || ""
            );

            profilePhotoStatus.textContent =
                "Profile photo updated successfully!";

            if (currentUser) {
                currentUser.profile_photo = data.profile_photo;
            }

        } catch (error) {
            profilePhotoStatus.textContent = error.message;

        } finally {
            uploadProfilePhotoBtn.disabled = false;
            profilePhotoInput.value = "";
        }
    });
}


// =====================================================
// REMOVE PROFILE PHOTO
// =====================================================

if (removeProfilePhotoBtn) {

    removeProfilePhotoBtn.addEventListener("click", async() => {

        if (!currentUser || !currentUser.profile_photo) {
            profilePhotoStatus.textContent =
                "No profile photo to remove.";

            return;
        }

        removeProfilePhotoBtn.disabled = true;
        profilePhotoStatus.textContent = "Removing photo...";

        try {
            await authenticatedFetch(
                "/auth/profile-photo", {
                    method: "DELETE"
                }
            );

            currentUser.profile_photo = null;

            updateProfilePhotoDisplay(
                null,
                currentUser.name
            );

            profilePhotoStatus.textContent =
                "Profile photo removed successfully.";

        } catch (error) {
            profilePhotoStatus.textContent = error.message;

        } finally {
            removeProfilePhotoBtn.disabled = false;
        }
    });
}

// =====================================================
// PLANT TRACKER
// =====================================================

let trackerState = {
    plants: [],
    selectedPlantId: null,
    selectedPlantProgress: [],
    view: "list"
};

function loadTracker() {
    fetchTrackedPlants();
}

async function fetchTrackedPlants() {
    try {
        const response = await authenticatedFetch("/tracker/plants");

        if (!response.ok) {
            throw new Error("Failed to load tracked plants.");
        }

        const data = await response.json();

        trackerState.plants = data.plants || [];
        trackerState.view = "list";

        updateTrackerStats();
        renderTrackerPlantsList();

        document.getElementById("trackerPlantsList").classList.remove("hidden");
        document.getElementById("trackerPlantDetail").classList.add("hidden");

    } catch (error) {
        console.error("Error loading tracker:", error);
        showError("Unable to load plant tracker. Please try again.");
    }
}

function updateTrackerStats() {
    const plants = trackerState.plants || [];
    let totalRecords = 0;
    let treatmentCount = 0;
    let recoveringCount = 0;

    plants.forEach(plant => {
        totalRecords += plant.total_scans || 0;

        if (plant.latest_progress_status === "monitoring" || plant.latest_progress_status === "treatment") {
            treatmentCount++;
        }

        if (plant.latest_progress_status === "improving") {
            recoveringCount++;
        }
    });

    document.getElementById("trackerTotalPlants").textContent = plants.length;
    document.getElementById("trackerTotalRecords").textContent = totalRecords;
    document.getElementById("trackerTreatmentCount").textContent = treatmentCount;
    document.getElementById("trackerRecoveringCount").textContent = recoveringCount;
}

function renderTrackerPlantsList() {
    const container = document.getElementById("trackerPlantsList");
    container.innerHTML = "";

    if (trackerState.plants.length === 0) {
        const emptyMsg = document.createElement("p");
        emptyMsg.className = "empty-state";
        emptyMsg.textContent = "No tracked plants yet. Go to Diagnosis History to start tracking a plant.";
        container.appendChild(emptyMsg);
        return;
    }

    const table = document.createElement("div");
    table.className = "tracker-table";

    trackerState.plants.forEach(plant => {
        const row = document.createElement("div");
        row.className = "tracker-table-row";

        const nameCell = document.createElement("div");
        nameCell.className = "tracker-cell";
        nameCell.textContent = plant.plant_name || "Unknown";

        const typeCell = document.createElement("div");
        typeCell.className = "tracker-cell";
        typeCell.textContent = plant.plant_type || "-";

        const diseaseCell = document.createElement("div");
        diseaseCell.className = "tracker-cell";
        diseaseCell.textContent = plant.latest_disease || "None";

        const statusCell = document.createElement("div");
        statusCell.className = "tracker-cell";

        const statusBadge = document.createElement("span");
        statusBadge.className = "status-badge";

        if (plant.latest_progress_status === "improving") {
            statusBadge.classList.add("improving");
            statusBadge.textContent = "↗ Improving";
        } else if (plant.latest_progress_status === "worsening") {
            statusBadge.classList.add("worsening");
            statusBadge.textContent = "↘ Worsening";
        } else if (plant.latest_progress_status === "recovered") {
            statusBadge.classList.add("recovered");
            statusBadge.textContent = "✓ Recovered";
        } else {
            statusBadge.classList.add("monitoring");
            statusBadge.textContent = "● Monitoring";
        }

        statusCell.appendChild(statusBadge);

        const scansCell = document.createElement("div");
        scansCell.className = "tracker-cell";
        scansCell.textContent = `${plant.total_scans || 0} scans`;

        const actionCell = document.createElement("div");
        actionCell.className = "tracker-cell tracker-action";

        const viewBtn = document.createElement("button");
        viewBtn.className = "btn-analyze btn-small";
        viewBtn.textContent = "View Details";
        viewBtn.addEventListener("click", () => showPlantDetail(plant.plant_id));

        actionCell.appendChild(viewBtn);

        row.appendChild(nameCell);
        row.appendChild(typeCell);
        row.appendChild(diseaseCell);
        row.appendChild(statusCell);
        row.appendChild(scansCell);
        row.appendChild(actionCell);

        table.appendChild(row);
    });

    container.appendChild(table);
}

function showPlantDetail(plantId) {
    trackerState.selectedPlantId = plantId;
    trackerState.view = "detail";

    fetchPlantProgress(plantId);

    document.getElementById("trackerPlantsList").classList.add("hidden");
    document.getElementById("trackerPlantDetail").classList.remove("hidden");
}

async function fetchPlantProgress(plantId) {
    try {
        const response = await authenticatedFetch(`/tracker/plants/${plantId}/progress`);

        if (!response.ok) {
            throw new Error("Failed to load plant progress.");
        }

        const data = await response.json();

        trackerState.selectedPlantProgress = data.timeline || [];

        renderPlantDetail(data);
        renderTrackerTimeline(data.timeline || []);
        await loadPlantCareTracker(plantId);

    } catch (error) {
        console.error("Error loading plant progress:", error);
        showError("Unable to load plant progress. Please try again.");
    }
}

function renderPlantDetail(data) {
    const plant = trackerState.plants.find(
        p => p.plant_id === trackerState.selectedPlantId
    );

    const plantName = plant ? plant.plant_name : "Plant Details";
    const plantStatus = plant ? plant.status : "-";
    const initialDisease = plant ? plant.initial_disease : "-";
    const latestDisease = plant ? plant.latest_disease : "-";
    const severityScore = plant ? plant.latest_severity_score : null;

    document.getElementById("trackerDetailPlantName").textContent = plantName;
    document.getElementById("trackerDetailPlantNameVal").textContent = plantName;
    document.getElementById("trackerDetailStatusVal").textContent = plantStatus;
    document.getElementById("trackerDetailInitialDiseaseVal").textContent = initialDisease;
    document.getElementById("trackerDetailLatestDiseaseVal").textContent = latestDisease;
    document.getElementById("trackerDetailSeverityVal").textContent =
        severityScore !== null && severityScore !== undefined ? severityScore : "-";
    if (severityScore !== null && severityScore !== undefined) {
        const score = Number(severityScore);

        document.getElementById("trackerDetailSeverityVal").textContent =
            score.toFixed(1) + "%";
    }

    document.getElementById("trackerDetailTotalUpdates").textContent = data.total_records || 0;
}
async function renderTrackerPhotoComparison(timeline, container) {
    const photos = timeline.filter(record =>
        record.image_path && record.id
    );

    if (photos.length === 0) return;

    const section = document.createElement("div");
    section.style.cssText =
        "background:#fff;padding:18px;border-radius:12px;margin:16px 0;border:1px solid #ddd;";

    const heading = document.createElement("h3");
    heading.textContent = "Before vs After Leaf Comparison";
    section.appendChild(heading);

    const grid = document.createElement("div");
    grid.style.cssText =
        "display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;";

    section.appendChild(grid);
    container.appendChild(section);

    const selectedPhotos = [photos[0]];

    if (photos.length > 1) {
        selectedPhotos.push(photos[photos.length - 1]);
    }

    for (let i = 0; i < selectedPhotos.length; i++) {
        const record = selectedPhotos[i];

        const card = document.createElement("div");
        const title = document.createElement("h4");
        title.textContent = i === 0 ? "Before – First Scan" : "After – Latest Scan";

        const image = document.createElement("img");
        image.alt = title.textContent;
        image.style.cssText =
            "width:100%;height:220px;object-fit:contain;background:#f3f4f6;border-radius:8px;";

        const date = document.createElement("p");
        date.textContent = formatScanDate(record.recorded_at);

        card.append(title, image, date);
        grid.appendChild(card);

        try {
            const response = await authenticatedFetch(
                `/tracker/progress/${record.id}/image`
            );

            const blob = await response.blob();
            image.src = URL.createObjectURL(blob);

        } catch (error) {
            console.error("Photo loading error:", error);
            image.alt = "Unable to load leaf photo";
        }
    }

    if (photos.length === 1) {
        const note = document.createElement("p");
        note.textContent = "Upload another scan to compare before and after.";
        section.appendChild(note);
    }
}

function renderTrackerRecoveryGraph(timeline, container) {
    const records = timeline.filter(record =>
        record.severity_score !== null &&
        record.severity_score !== undefined &&
        Number.isFinite(Number(record.severity_score))
    );

    if (records.length === 0) return;

    const section = document.createElement("div");
    section.className = "tracker-recovery-graph";
    section.style.cssText =
        "background:#fff;padding:18px;border-radius:12px;margin:16px 0;border:1px solid #ddd;";

    const heading = document.createElement("h3");
    heading.textContent = "Plant Visual Health Progress";
    heading.style.marginBottom = "6px";

    const description = document.createElement("p");
    description.textContent =
        "Estimated leaf greenness score from recorded AI scans.";
    description.style.fontSize = "13px";
    description.style.color = "#666";

    const firstScore = Number(records[0].severity_score);
    const latestScore = Number(
        records[records.length - 1].severity_score
    );

    const hasComparison = records.length >= 2;
    const change = latestScore - firstScore;

    let trend = "Need another scan";

    if (hasComparison) {
        if (change > 2) {
            trend = "Improving";
        } else if (change < -2) {
            trend = "Declining";
        } else {
            trend = "Stable";
        }
    }

    const summary = document.createElement("div");
    summary.style.cssText =
        "display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin:18px 0;";

    function addMetric(label, value) {
        const card = document.createElement("div");
        card.style.cssText =
            "background:#f0fdf4;padding:14px;border-radius:10px;";

        const title = document.createElement("p");
        title.textContent = label;
        title.style.cssText = "font-size:13px;color:#555;";

        const result = document.createElement("h3");
        result.textContent = value;
        result.style.cssText = "margin-top:6px;color:#166534;";

        card.appendChild(title);
        card.appendChild(result);
        summary.appendChild(card);
    }

    addMetric("Initial Health", firstScore.toFixed(1) + "%");
    addMetric("Latest Health", latestScore.toFixed(1) + "%");

    addMetric(
        "Change",
        hasComparison ?
        (change > 0 ? "+" : "") + change.toFixed(1) + " points" :
        "Awaiting next scan"
    );

    addMetric("Visual Trend", trend);
    const improvementSummary = document.createElement("p");

    if (!hasComparison) {
        improvementSummary.textContent =
            "Upload another leaf scan to measure visual changes.";
    } else if (change > 0) {
        improvementSummary.textContent =
            `Visual greenness increased by ${change.toFixed(1)} percentage points since the first scan.`;
    } else if (change < 0) {
        improvementSummary.textContent =
            `Visual greenness decreased by ${Math.abs(change).toFixed(1)} percentage points since the first scan.`;
    } else {
        improvementSummary.textContent =
            "Visual greenness has not changed since the first scan.";
    }

    improvementSummary.style.cssText =
        "font-size:14px;color:#166534;margin:12px 0;font-weight:600;";

    summary.appendChild(improvementSummary);


    const canvas = document.createElement("canvas");
    canvas.width = 900;
    canvas.height = 320;
    canvas.style.width = "100%";
    canvas.style.maxWidth = "none";
    canvas.style.display = "block";

    section.appendChild(heading);
    section.appendChild(description);
    section.appendChild(summary);
    section.appendChild(canvas);
    container.appendChild(section);

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const width = canvas.width;
    const height = canvas.height;
    const left = 48;
    const right = 20;
    const top = 20;
    const bottom = 48;

    const chartWidth = width - left - right;
    const chartHeight = height - top - bottom;
    const scoreValues = records.map(record => Math.max(0, Math.min(100, Number(record.severity_score))));
    const scoreMin = Math.min(...scoreValues);
    const scoreMax = Math.max(...scoreValues);
    const axisPadding = Math.max(1.5, (scoreMax - scoreMin) * 0.35);
    const axisMin = Math.max(0, Math.floor((scoreMin - axisPadding) * 2) / 2);
    const axisMax = Math.min(100, Math.ceil((scoreMax + axisPadding) * 2) / 2);
    const axisRange = Math.max(1, axisMax - axisMin);

    ctx.clearRect(0, 0, width, height);
    ctx.font = "12px Arial";
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";

    // Draw horizontal grid and percentage labels.
    for (let step = 0; step <= 4; step++) {
        const value = axisMax - (axisRange * step / 4);
        const y = top + chartHeight -
            ((value - axisMin) / axisRange) * chartHeight;

        ctx.beginPath();
        ctx.strokeStyle = "#e5e7eb";
        ctx.moveTo(left, y);
        ctx.lineTo(width - right, y);
        ctx.stroke();

        ctx.fillStyle = "#555";
        ctx.fillText(value + "%", left - 8, y);
    }

    const firstDate = new Date(records[0].recorded_at);

    const points = records.map((record, index) => {
        const score = Math.max(
            0,
            Math.min(100, Number(record.severity_score))
        );

        const x = records.length === 1 ?
            left + chartWidth / 2 :
            left + (index / (records.length - 1)) * chartWidth;

        const scanDate = new Date(record.recorded_at);
        const day = Math.max(
            1,
            Math.floor(
                (scanDate - firstDate) / 86400000
            ) + 1
        );

        const y = top + chartHeight -
            ((score - axisMin) / axisRange) * chartHeight;

        return { x, y, score, day };
    });

    // Draw connecting line.
    ctx.beginPath();
    ctx.strokeStyle = "#16a34a";
    ctx.lineWidth = 3;

    points.forEach((point, index) => {
        if (index === 0) {
            ctx.moveTo(point.x, point.y);
        } else {
            ctx.lineTo(point.x, point.y);
        }
    });

    ctx.stroke();

    // Draw scan points and labels.
    points.forEach((point, index) => {
        ctx.beginPath();
        ctx.fillStyle = "#16a34a";
        ctx.arc(point.x, point.y, 5, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = "#222";
        ctx.textAlign = "center";
        ctx.fillText(
            point.score.toFixed(1) + "%",
            point.x,
            point.y - 14
        );

        ctx.fillStyle = "#555";
        ctx.fillText(
            new Date(records[index].recorded_at).toLocaleDateString(undefined, { day: "numeric", month: "short" }),
            point.x,
            height - 20
        );
    });
}

function renderTrackerTimeline(timeline) {
    const container = document.getElementById("trackerTimelineList");
    container.innerHTML = "";

    if (!timeline || timeline.length === 0) {
        const emptyMsg = document.createElement("p");
        emptyMsg.className = "empty-state";
        emptyMsg.textContent = "No progress records yet. Use 'Log Progress' to add your first update.";
        container.appendChild(emptyMsg);
        return;
    }
    // Display plant visual health graph
    renderTrackerRecoveryGraph(timeline, container);
    renderTrackerPhotoComparison(timeline, container);


    const timelineList = document.createElement("div");
    timelineList.className = "tracker-timeline";

    timeline.forEach((record, index) => {
        const timelineItem = document.createElement("div");
        timelineItem.className = "tracker-timeline-item";

        const timelineMarker = document.createElement("div");
        timelineMarker.className = "tracker-timeline-marker";

        if (record.progress_status === "improving") {
            timelineMarker.classList.add("improving");
        } else if (record.progress_status === "worsening") {
            timelineMarker.classList.add("worsening");
        } else if (record.progress_status === "recovered") {
            timelineMarker.classList.add("recovered");
        } else {
            timelineMarker.classList.add("monitoring");
        }

        timelineItem.appendChild(timelineMarker);

        const timelineContent = document.createElement("div");
        timelineContent.className = "tracker-timeline-content";

        const header = document.createElement("div");
        header.className = "tracker-timeline-header";

        const date = new Date(record.recorded_at);
        const dateStr = date.toLocaleString();

        const dateSpan = document.createElement("span");
        dateSpan.className = "tracker-date";
        dateSpan.textContent = dateStr;

        const diseaseSpan = document.createElement("span");
        diseaseSpan.className = "tracker-disease";
        diseaseSpan.textContent = record.disease_name || "No disease";

        header.appendChild(dateSpan);
        header.appendChild(diseaseSpan);

        const statusRow = document.createElement("div");
        statusRow.className = "tracker-status-row";

        const statusLabel = document.createElement("span");
        statusLabel.className = "tracker-label";
        statusLabel.textContent = "Status: ";

        const statusValue = document.createElement("span");
        statusValue.className = "tracker-value";
        statusValue.textContent = record.progress_status || "unknown";

        statusRow.appendChild(statusLabel);
        statusRow.appendChild(statusValue);

        timelineContent.appendChild(header);
        timelineContent.appendChild(statusRow);

        if (record.severity_score !== null && record.severity_score !== undefined) {
            const severityRow = document.createElement("div");
            severityRow.className = "tracker-status-row";

            const severityLabel = document.createElement("span");
            severityLabel.className = "tracker-label";
            severityLabel.textContent = "Leaf Health: ";

            const severityValue = document.createElement("span");
            severityValue.className = "tracker-value";
            const score = Number(record.severity_score);
            severityValue.textContent = `${score.toFixed(1)}%`;

            severityRow.appendChild(severityLabel);
            severityRow.appendChild(severityValue);

            timelineContent.appendChild(severityRow);
        }

        if (record.observations) {
            const obsRow = document.createElement("div");
            obsRow.className = "tracker-observations";

            const obsLabel = document.createElement("span");
            obsLabel.className = "tracker-label";
            obsLabel.textContent = "Observations: ";

            const obsValue = document.createElement("span");
            obsValue.className = "tracker-value";
            obsValue.textContent = record.observations;

            obsRow.appendChild(obsLabel);
            obsRow.appendChild(obsValue);

            timelineContent.appendChild(obsRow);
        }

        if (record.treatment_applied) {
            const treatmentRow = document.createElement("div");
            treatmentRow.className = "tracker-status-row";

            const treatmentLabel = document.createElement("span");
            treatmentLabel.className = "tracker-label";
            treatmentLabel.textContent = "Treatment: ";

            const treatmentValue = document.createElement("span");
            treatmentValue.className = "tracker-value";
            treatmentValue.textContent = record.treatment_applied;

            treatmentRow.appendChild(treatmentLabel);
            treatmentRow.appendChild(treatmentValue);

            timelineContent.appendChild(treatmentRow);
        }

        timelineItem.appendChild(timelineContent);
        timelineList.appendChild(timelineItem);
    });

    container.appendChild(timelineList);

    document.getElementById("trackerUpdateForm").classList.remove("hidden");
}

function showUpdateForm() {
    document.getElementById("trackerUpdateForm").classList.add("hidden");
    document.getElementById("trackerUpdateForm").classList.remove("hidden");
}

// Back to plants list
const backToPlantsBtn = document.getElementById("backToPlantsBtn");

if (backToPlantsBtn) {
    backToPlantsBtn.addEventListener("click", () => {
        fetchTrackedPlants();
    });
}

// Start tracking button
const startTrackingBtn = document.getElementById("startTrackingBtn");

if (startTrackingBtn) {
    startTrackingBtn.addEventListener("click", () => {
        openPlantAIPage("history");
    });
}

// Show/hide update form
const logProgressBtn = document.getElementById("logProgressBtn");

if (logProgressBtn) {
    logProgressBtn.addEventListener("click", showUpdateForm);
}

// Cancel update
const cancelUpdateBtn = document.getElementById("cancelUpdateBtn");

if (cancelUpdateBtn) {
    cancelUpdateBtn.addEventListener("click", () => {
        document.getElementById("trackerUpdateForm").classList.add("hidden");
    });
}

// Submit update
const trackerUpdateFormElement = document.getElementById("trackerUpdateFormElement");

if (trackerUpdateFormElement) {
    trackerUpdateFormElement.addEventListener("submit", async(e) => {
        e.preventDefault();

        const diseaseName = document.getElementById("trackerDiseaseName").value;
        const severityScore = parseFloat(document.getElementById("trackerSeverityScore").value) || 0.0;
        const progressStatus = document.getElementById("trackerProgressStatus").value;
        const treatmentApplied = document.getElementById("trackerTreatmentApplied").value;
        const observations = document.getElementById("trackerObservations").value;

        const formData = new FormData();
        if (diseaseName) formData.append("disease_name", diseaseName);
        if (severityScore !== 0.0) formData.append("severity_score", severityScore);
        formData.append("progress_status", progressStatus);
        if (treatmentApplied) formData.append("treatment_applied", treatmentApplied);
        if (observations) formData.append("observations", observations);

        try {
            const response = await authenticatedFetch(
                `/tracker/update/${trackerState.selectedPlantId}`, {
                    method: "POST",
                    body: formData
                }
            );

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || "Failed to update progress.");
            }

            const data = await response.json();
            console.log("Progress updated:", data);

            // Refresh the plant progress
            fetchPlantProgress(trackerState.selectedPlantId);

            // Reset form
            trackerUpdateFormElement.reset();
            document.getElementById("trackerUpdateForm").classList.add("hidden");

            showSuccess("Progress updated successfully!");

        } catch (error) {
            console.error("Error updating progress:", error);
            showError(error.message || "Failed to update progress. Please try again.");
        }
    });
}

function showError(message) {
    const banner = document.getElementById("errorBanner");
    const text = document.getElementById("errorText");

    if (banner && text) {
        text.textContent = message;
        banner.classList.remove("hidden");
        banner.classList.add("error");

        setTimeout(() => {
            banner.classList.add("hidden");
            banner.classList.remove("error");
        }, 5000);
    }
}

function showSuccess(message) {
    const banner = document.getElementById("errorBanner");

    if (banner) {
        banner.textContent = message;
        banner.classList.remove("hidden");
        banner.classList.remove("error");
        banner.classList.add("success");

        setTimeout(() => {
            banner.classList.add("hidden");
            banner.classList.remove("success");
        }, 5000);
    }
}

// =====================================================
// REFRESH DASHBOARD AFTER A SUCCESSFUL DIAGNOSIS
// =====================================================

// Wrap existing prediction function without changing inference.
const originalPredictApi = predictApi;

predictApi = async function(file) {
    const result = await originalPredictApi(file);

    // Give the backend a moment to commit the history record.
    setTimeout(function() {
        const dashboard = dashboardElement("dashboardPage");

        if (dashboard && !dashboard.classList.contains("hidden")) {
            loadDashboard();
        }
    }, 300);

    return result;
};

// =====================================================
// INITIAL SESSION DISPLAY
// =====================================================

// Existing verifySession() calls showScanner() when login is valid.
// The updated showScanner() now opens the dashboard.
// ==========================================
// PLANTAI AGRICULTURAL CHATBOT
// ==========================================

let currentChatConversationId = null;
let chatIsSending = false;

// =============================================
// PLANTAI VOICE INPUT
// =============================================

let plantAIRecognition = null;

const chatMicButton = $("chatMicBtn");

if (chatMicButton) {
    chatMicButton.addEventListener("click", function() {

        const SpeechRecognition =
            window.SpeechRecognition ||
            window.webkitSpeechRecognition;

        if (!SpeechRecognition) {
            alert(
                "Voice input is not supported in this browser. Please use Google Chrome."
            );
            return;
        }

        if (plantAIRecognition) {
            plantAIRecognition.stop();
            plantAIRecognition = null;
            return;
        }

        plantAIRecognition = new SpeechRecognition();

        const languageSelector = $("languageSelector");
        const selectedLanguage = languageSelector ?
            languageSelector.value :
            "en";

        const voiceLanguages = {
            en: "en-IN",
            kn: "kn-IN",
            hi: "hi-IN"
        };

        plantAIRecognition.lang =
            voiceLanguages[selectedLanguage] || "en-IN";

        plantAIRecognition.continuous = false;
        plantAIRecognition.interimResults = false;

        plantAIRecognition.onstart = function() {
            chatMicButton.textContent = "🔴";
            chatMicButton.title = "Listening...";
            chatMicButton.classList.add("recording");
        };


        plantAIRecognition.onresult = function(event) {

            const result = event.results[event.resultIndex];

            if (!result || !result.isFinal) return;

            const transcript = result[0].transcript.trim();

            const chatInput = $("chatInput");

            if (chatInput && transcript) {
                chatInput.value = transcript;
                chatInput.focus();
            }

            plantAIRecognition.stop();
        };


        plantAIRecognition.onerror = function(event) {
            console.error("Voice recognition error:", event.error);

            if (event.error === "not-allowed") {
                alert("Please allow microphone access in your browser.");
            } else if (event.error !== "no-speech") {
                alert("Voice recognition failed. Please try again.");
            }
        };

        plantAIRecognition.onend = function() {
            chatMicButton.textContent = "🎙️";
            chatMicButton.title = "Voice input";
            chatMicButton.classList.remove("recording");

            plantAIRecognition = null;
        };

        try {
            plantAIRecognition.start();
        } catch (error) {
            console.error("Unable to start voice input:", error);
            plantAIRecognition = null;
        }
    });
}

// =============================================
// PLANTAI CHAT RESPONSE FORMATTER
// =============================================







function formatChatResponse(content, container) {

    // Normalize compact local-model output into separate Markdown blocks.
    // This handles numbered points and bullets even when the model sends one paragraph.
    const normalizedContent = String(content || "")
        .replace(/\r\n?/g, "\n")
        .replace(/([^\n])\s+(?=\d{1,2}[.)]\s+)/g, "$1\n")
        .replace(/([^\n])\s+(?=[•*-]\s+)/g, "$1\n")
        .replace(/\s+(#{1,3}\s+)/g, "\n$1");
    const lines = normalizedContent.split(/\n+/);
    let currentList = null;
    let currentListType = null;
    let nextOrderedNumber = 1;

    function closeList() {
        currentList = null;
        currentListType = null;
    }

    function addInlineFormatting(parent, text) {

        const pattern = /(\*\*.*?\*\*|__.*?__|`[^`]+`|\*[^*]+\*)/g;
        let lastIndex = 0;
        let match;

        while ((match = pattern.exec(text)) !== null) {

            if (match.index > lastIndex) {
                parent.appendChild(document.createTextNode(
                    text.slice(lastIndex, match.index)
                ));
            }

            const token = match[0];
            const element = document.createElement(
                token.startsWith("**") || token.startsWith("__") ?
                "strong" :
                token.startsWith("`") ? "code" : "em"
            );

            element.textContent =
                token.startsWith("**") || token.startsWith("__") ?
                token.slice(2, -2) :
                token.startsWith("`") ?
                token.slice(1, -1) :
                token.slice(1, -1);

            parent.appendChild(element);
            lastIndex = pattern.lastIndex;
        }

        if (lastIndex < text.length) {
            parent.appendChild(document.createTextNode(
                text.slice(lastIndex)
            ));
        }
    }

    function getTableCells(line) {
        return line.trim()
            .replace(/^\|/, "")
            .replace(/\|$/, "")
            .split("|")
            .map(cell => cell.trim());
    }

    function isTableSeparator(line) {
        return /^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?$/.test(line.trim());
    }

    function renderTable(headerLine, separatorLine, bodyLines) {

        closeList();

        const wrapper = document.createElement("div");
        wrapper.className = "chat-table-wrapper";

        const table = document.createElement("table");
        table.className = "chat-response-table";

        const headers = getTableCells(headerLine);
        const head = document.createElement("thead");
        const headerRow = document.createElement("tr");

        headers.forEach(function(value) {
            const th = document.createElement("th");
            addInlineFormatting(th, value);
            headerRow.appendChild(th);
        });

        head.appendChild(headerRow);
        table.appendChild(head);

        const body = document.createElement("tbody");

        bodyLines.forEach(function(line) {

            const cells = getTableCells(line);
            const row = document.createElement("tr");

            headers.forEach(function(header, index) {
                const td = document.createElement("td");
                addInlineFormatting(td, cells[index] || "—");
                row.appendChild(td);
            });

            body.appendChild(row);
        });

        table.appendChild(body);
        wrapper.appendChild(table);
        container.appendChild(wrapper);
    }

    for (let i = 0; i < lines.length; i++) {

        const trimmed = lines[i].trim();

        // Ignore standalone Markdown separator lines
        if (/^[-=_]{3,}$/.test(trimmed)) {
            closeList();
            continue;
        }
        if (!trimmed) {
            closeList();
            continue;
        }

        // Markdown tables
        if (
            trimmed.includes("|") &&
            i + 1 < lines.length &&
            isTableSeparator(lines[i + 1])
        ) {

            const headerLine = trimmed;
            i += 2;

            const bodyLines = [];

            while (
                i < lines.length &&
                lines[i].trim().includes("|") &&
                lines[i].trim() !== ""
            ) {
                bodyLines.push(lines[i].trim());
                i++;
            }

            renderTable(headerLine, lines[i - 1], bodyLines);
            i--;
            continue;
        }

        // Markdown headings
        const headingMatch = trimmed.match(/^(#{1,3})\s+(.+)$/);

        if (headingMatch) {

            closeList();
            nextOrderedNumber = 1;

            const heading = document.createElement(
                headingMatch[1].length === 1 ? "h3" :
                headingMatch[1].length === 2 ? "h4" : "h5"
            );

            addInlineFormatting(heading, headingMatch[2]);
            container.appendChild(heading);
            continue;
        }

        // Standalone bold headings
        const boldHeading = trimmed.match(/^\*\*(.+)\*\*:?$/);

        if (boldHeading) {

            closeList();
            nextOrderedNumber = 1;

            const heading = document.createElement("h4");
            addInlineFormatting(heading, boldHeading[1]);
            container.appendChild(heading);
            continue;
        }

        // Bullet and numbered lists
        const bulletMatch = trimmed.match(/^[-*•]\s+(.+)$/);
        const numberMatch = trimmed.match(/^\d+[.)]\s+(.+)$/);

        if (bulletMatch || numberMatch) {

            const type = bulletMatch ? "ul" : "ol";

            if (currentListType !== type) {
                closeList();

                currentList = document.createElement(type);
                currentListType = type;

                if (type === "ol") {
                    currentList.start = nextOrderedNumber;
                }

                container.appendChild(currentList);
            }

            const item = document.createElement("li");

            addInlineFormatting(
                item,
                bulletMatch ? bulletMatch[1] : numberMatch[1]
            );

            currentList.appendChild(item);

            if (numberMatch) {
                nextOrderedNumber = Number(numberMatch[0].match(/^\d+/)[0]) + 1;
            }

            continue;
        }

        closeList();
        nextOrderedNumber = 1;

        const paragraph = document.createElement("p");
        addInlineFormatting(paragraph, trimmed);
        container.appendChild(paragraph);
    }
}




// Create and display a chat message safely

// Create and display a chat message safely
function addChatMessage(role, content, imageUrl = null) {
    const messagesContainer = $("chatMessages");

    if (!messagesContainer) return;

    const welcome = $("chatWelcome");

    if (welcome) {
        hide(welcome);
    }

    const messageElement = document.createElement("div");
    messageElement.className = "chat-message " + role + " chat-message-enter";

    const avatar = document.createElement("div");
    avatar.className = "chat-message-avatar";
    avatar.textContent = role === "user" ? "👤" : "🌿";

    const bubble = document.createElement("div");
    bubble.className = "chat-message-bubble";

    // Display uploaded image when available
    if (imageUrl) {
        const image = document.createElement("img");

        image.src = imageUrl;
        image.alt = "Uploaded plant specimen";
        image.className = "chat-uploaded-image";

        image.onload = () => {
            console.log("PlantAI chat image loaded successfully.");
        };

        image.onerror = () => {
            console.error("PlantAI chat image failed to load:", image.src);
            image.alt = "Unable to display uploaded image";
        };

        bubble.appendChild(image);
    }

    // Display message text
    // Display formatted message text
    if (content) {
        const messageText = document.createElement("div");
        messageText.className = "chat-formatted-content";

        formatChatResponse(content, messageText);

        bubble.appendChild(messageText);
    }

    // Voice output for PlantAI responses
    if (role === "assistant" && content) {

        const speakButton = document.createElement("button");

        speakButton.type = "button";
        speakButton.className = "chat-speak-btn";
        speakButton.textContent = "🔊";
        speakButton.title = "Listen to this response";


        speakButton.addEventListener("click", function() {

            if (!window.speechSynthesis) {
                alert("Voice output is not supported in this browser.");
                return;
            }

            // Pause currently speaking response
            if (window.speechSynthesis.speaking &&
                !window.speechSynthesis.paused) {

                window.speechSynthesis.pause();
                speakButton.textContent = "▶️";
                speakButton.title = "Resume speaking";
                return;
            }

            // Resume paused response
            if (window.speechSynthesis.paused) {

                window.speechSynthesis.resume();
                speakButton.textContent = "⏸️";
                speakButton.title = "Pause speaking";
                return;
            }

            // Start a new voice response
            window.speechSynthesis.cancel();

            const utterance = new SpeechSynthesisUtterance(content);

            const languageSelector = $("languageSelector");
            const selectedLanguage = languageSelector ?
                languageSelector.value :
                "en";

            const voiceLanguages = {
                en: "en-IN",
                kn: "kn-IN",
                hi: "hi-IN"
            };

            utterance.lang = voiceLanguages[selectedLanguage] || "en-IN";

            utterance.onend = function() {
                speakButton.textContent = "🔊";
                speakButton.title = "Listen to this response";
            };

            utterance.onerror = function() {
                speakButton.textContent = "🔊";
                speakButton.title = "Listen to this response";
            };

            speakButton.textContent = "⏸️";
            speakButton.title = "Pause speaking";

            window.speechSynthesis.speak(utterance);
        });


        bubble.appendChild(speakButton);
    }

    messageElement.appendChild(avatar);
    messageElement.appendChild(bubble);

    messagesContainer.appendChild(messageElement);
    // Smoothly scroll to the newest message
    requestAnimationFrame(function() {
        messagesContainer.scrollTo({
            top: messagesContainer.scrollHeight,
            behavior: "smooth"
        });
    });
}


// Load all previous conversations
async function loadChatConversations() {
    const list = $("chatConversationList");

    if (!list) return;

    list.textContent = "Loading conversations...";

    try {
        const response = await authenticatedFetch("/chat/conversations");
        const conversations = await response.json();

        list.replaceChildren();

        if (!conversations.length) {
            const empty = document.createElement("p");
            empty.className = "empty-state";
            empty.textContent = "Your conversations will appear here.";
            list.appendChild(empty);
            return;
        }

        conversations.forEach(conversation => {
            const button = document.createElement("button");

            button.type = "button";
            button.className = "chat-history-item";
            button.textContent = conversation.title;

            if (conversation.id === currentChatConversationId) {
                button.classList.add("active");
            }

            button.addEventListener("click", () => {
                loadChatConversation(conversation.id);
            });

            list.appendChild(button);
        });

    } catch (error) {
        list.textContent = error.message || "Unable to load conversations.";
    }
}


// Open an existing conversation
async function loadChatConversation(conversationId) {
    try {
        const response = await authenticatedFetch(
            "/chat/conversations/" + conversationId
        );

        const conversation = await response.json();

        currentChatConversationId = conversationId;

        const languageSelector = $("languageSelector");

        if (languageSelector && conversation.language) {
            languageSelector.value = conversation.language;
        }

        const messagesContainer = $("chatMessages");
        messagesContainer.replaceChildren();


        for (const message of conversation.messages) {
            let imageUrl = null;

            if (message.image_url) {
                try {
                    const imageResponse = await authenticatedFetch(
                        message.image_url
                    );

                    const imageBlob = await imageResponse.blob();
                    imageUrl = URL.createObjectURL(imageBlob);

                } catch (imageError) {
                    console.error(
                        "Unable to load saved chat image:",
                        imageError
                    );
                }
            }

            addChatMessage(
                message.role,
                message.content,
                imageUrl
            );
        }

        await loadChatConversations();

    } catch (error) {
        alert(error.message || "Unable to open conversation.");
    }
}


// Send a message to the AI

async function sendChatMessage() {
    if (chatIsSending) return;

    const input = $("chatInput");
    const message = input.value.trim();

    if (!message) return;

    chatIsSending = true;

    const sendButton = $("sendChatBtn");
    const typing = $("chatTyping");

    input.value = "";
    input.disabled = true;

    if (sendButton) {
        sendButton.disabled = true;
    }

    addChatMessage("user", message);
    show(typing);

    try {
        const languageSelector = $("languageSelector");

        const selectedLanguage =
            languageSelector && languageSelector.value ?
            languageSelector.value : "en";

        const response = await authenticatedFetch("/chat/message", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message,
                language: selectedLanguage,
                conversation_id: currentChatConversationId
            })
        });

        if (!response.ok) {
            let errorMessage = "Unable to generate a response.";

            try {
                const errorData = await response.json();
                errorMessage = errorData.detail || errorMessage;
            } catch {}

            throw new Error(errorMessage);
        }

        if (!response.body) {
            throw new Error("Streaming is not supported by this response.");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        let buffer = "";
        let fullResponse = "";
        let streamError = null;

        // Create the assistant message container
        addChatMessage("assistant", "");

        const messagesContainer = $("chatMessages");
        const assistantMessages =
            messagesContainer.querySelectorAll(".chat-message.assistant");

        const assistantBubble =
            assistantMessages[assistantMessages.length - 1]
            .querySelector(".chat-message-bubble");

        const messageText = document.createElement("div");
        messageText.className = "chat-formatted-content";
        assistantBubble.appendChild(messageText);

        hide(typing);

        function processStreamLine(line) {
            if (!line.trim()) return;

            const event = JSON.parse(line);

            if (event.type === "meta") {
                currentChatConversationId = event.conversation_id;
            } else if (event.type === "token") {
                fullResponse += event.content;

                // Display each generated chunk immediately
                messageText.textContent = fullResponse;

                messagesContainer.scrollTop =
                    messagesContainer.scrollHeight;
            } else if (event.type === "error") {
                streamError = event.message;
            }
        }

        while (true) {
            const { value, done } = await reader.read();

            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            const lines = buffer.split("\n");
            buffer = lines.pop();

            for (const line of lines) {
                processStreamLine(line);
            }
        }

        buffer += decoder.decode();

        if (buffer.trim()) {
            processStreamLine(buffer);
        }

        if (streamError) {
            throw new Error(streamError);
        }

        if (!fullResponse) {
            throw new Error("The AI returned an empty response.");
        }

        // Apply the existing response formatting after streaming
        messageText.textContent = "";
        formatChatResponse(fullResponse, messageText);

        // Add voice output button
        const speakButton = document.createElement("button");
        speakButton.type = "button";
        speakButton.className = "chat-speak-btn";
        speakButton.textContent = "🔊";
        speakButton.title = "Listen to this response";

        speakButton.addEventListener("click", function() {
            if (!window.speechSynthesis) {
                alert("Voice output is not supported in this browser.");
                return;
            }

            if (window.speechSynthesis.speaking &&
                !window.speechSynthesis.paused) {
                window.speechSynthesis.pause();
                speakButton.textContent = "▶️";
                speakButton.title = "Resume speaking";
                return;
            }

            if (window.speechSynthesis.paused) {
                window.speechSynthesis.resume();
                speakButton.textContent = "⏸️";
                speakButton.title = "Pause speaking";
                return;
            }

            window.speechSynthesis.cancel();

            const utterance =
                new SpeechSynthesisUtterance(fullResponse);

            const voiceLanguages = {
                en: "en-IN",
                kn: "kn-IN",
                hi: "hi-IN"
            };

            utterance.lang =
                voiceLanguages[selectedLanguage] || "en-IN";

            utterance.onend = function() {
                speakButton.textContent = "🔊";
                speakButton.title = "Listen to this response";
            };

            utterance.onerror = function() {
                speakButton.textContent = "🔊";
                speakButton.title = "Listen to this response";
            };

            speakButton.textContent = "⏸️";
            speakButton.title = "Pause speaking";

            window.speechSynthesis.speak(utterance);
        });

        assistantBubble.appendChild(speakButton);

        await loadChatConversations();

    } catch (error) {
        addChatMessage(
            "assistant",
            "Sorry, I couldn't process your request. " +
            (error.message || "Please try again.")
        );

    } finally {
        hide(typing);
        chatIsSending = false;
        input.disabled = false;

        if (sendButton) {
            sendButton.disabled = false;
        }

        input.focus();
    }
}



// Start a new conversation
function startNewChat() {
    currentChatConversationId = null;

    const messagesContainer = $("chatMessages");

    if (messagesContainer) {
        messagesContainer.replaceChildren();

        const welcome = document.createElement("div");
        welcome.className = "chat-welcome";
        welcome.id = "chatWelcome";

        const heading = document.createElement("h2");
        heading.textContent = "Hello! Welcome to PlantAI.";

        const description = document.createElement("p");
        description.textContent =
            "Ask me about plant diseases, crop cultivation, soil health, irrigation, fertilizers and sustainable agriculture.";

        welcome.appendChild(heading);
        welcome.appendChild(description);

        messagesContainer.appendChild(welcome);
    }

    loadChatConversations();

    const input = $("chatInput");

    if (input) {
        input.value = "";
        input.focus();
    }
}


// Chatbot event listeners
// Chatbot event listeners

// =====================================================
// PLANTAI CHATBOT EVENT LISTENERS
// =====================================================

// app.js is loaded at the bottom of index.html,
// so chatbot elements are already available here.

const sendButton = $("sendChatBtn");
const chatInputElement = $("chatInput");
const newChatButton = $("newChatBtn");

console.log("PlantAI chatbot controls:", {
    sendButtonFound: !!sendButton,
    chatInputFound: !!chatInputElement,
    newChatButtonFound: !!newChatButton
});

// Send button
if (sendButton) {
    sendButton.addEventListener("click", function(event) {

        event.preventDefault();

        console.log("PlantAI Send button clicked");

        if (chatIsSending) return;

        if (selectedChatImage) {
            sendChatImage();
        } else {
            sendChatMessage();
        }
    });
}

// New conversation
if (newChatButton) {
    newChatButton.addEventListener("click", function() {
        startNewChat();
    });
}

// Enter key to send, Shift + Enter for a new line
if (chatInputElement) {
    chatInputElement.addEventListener("keydown", function(event) {

        if (event.key === "Enter" && !event.shiftKey) {

            event.preventDefault();

            if (chatIsSending) return;

            if (selectedChatImage) {
                sendChatImage();
            } else {
                sendChatMessage();
            }
        }
    });
}

// Suggested prompts
document.querySelectorAll(".chat-suggestion").forEach(function(button) {

    button.addEventListener("click", function() {

        if (chatIsSending || !chatInputElement) return;

        chatInputElement.value = button.textContent.trim();

        sendChatMessage();
    });
});

console.log("PlantAI chatbot event listeners initialized.");


// =====================================================
// PLANTAI CHATBOT - IMAGE ANALYSIS WITH QWEN VISION
// =====================================================

const chatImageButton = $("chatImageButton");
const chatImageInput = $("chatImageInput");
const chatCropInput = $("chatCropInput");
const chatSymptomsInput = $("chatSymptomsInput");
const chatImagePreview = $("chatImagePreview");

let selectedChatImage = null;

// Open image picker
if (chatImageButton && chatImageInput) {
    chatImageButton.addEventListener("click", () => {
        chatImageInput.click();
    });
}

// Display selected image preview
if (chatImageInput) {
    chatImageInput.addEventListener("change", () => {
        const file = chatImageInput.files[0];

        if (!file) return;

        if (!file.type.startsWith("image/")) {
            alert("Please select a valid image.");
            chatImageInput.value = "";
            return;
        }

        if (file.size > 8 * 1024 * 1024) {
            alert("Image size must not exceed 8 MB.");
            chatImageInput.value = "";
            return;
        }

        selectedChatImage = file;

        chatImagePreview.replaceChildren();

        const image = document.createElement("img");
        image.src = URL.createObjectURL(file);
        image.alt = "Selected plant image";

        const filename = document.createElement("span");
        filename.textContent = file.name;

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.textContent = "✕";
        removeButton.title = "Remove image";

        removeButton.addEventListener("click", () => {
            selectedChatImage = null;
            chatImageInput.value = "";
            chatImagePreview.replaceChildren();
            hide(chatImagePreview);
        });

        chatImagePreview.append(image, filename, removeButton);
        show(chatImagePreview);
    });
}

// Send image to Qwen vision model
async function sendChatImage() {
    if (chatIsSending || !selectedChatImage) return;

    if (!authToken) {
        showAuthentication();
        return;
    }

    chatIsSending = true;

    const sendButton = $("sendChatBtn");
    const typing = $("chatTyping");
    const input = $("chatInput");

    const crop = chatCropInput.value.trim() || "Unknown";
    const symptoms = chatSymptomsInput.value.trim() || "Not specified";

    const formData = new FormData();

    formData.append("image", selectedChatImage);
    formData.append("crop", crop);
    formData.append("symptoms", symptoms);
    const languageSelector = $("languageSelector");

    const selectedLanguage = languageSelector && languageSelector.value ?
        languageSelector.value :
        "en";

    formData.append("language", selectedLanguage);

    if (currentChatConversationId !== null) {
        formData.append(
            "conversation_id",
            String(currentChatConversationId)
        );
    }

    const imageToSend = selectedChatImage;

    if (sendButton) sendButton.disabled = true;
    if (input) input.disabled = true;
    if (chatImageButton) chatImageButton.disabled = true;

    const localImageUrl = URL.createObjectURL(imageToSend);

    addChatMessage(
        "user",
        "🌿 Plant image uploaded\nCrop: " + crop +
        "\nReported symptoms: " + symptoms,
        localImageUrl
    );

    show(typing);

    try {
        const response = await authenticatedFetch(
            "/chat/analyze-image", {
                method: "POST",
                body: formData
            }
        );

        const data = await response.json();

        currentChatConversationId = data.conversation_id;

        addChatMessage(
            "assistant",
            data.assistant_response
        );

        selectedChatImage = null;
        chatImageInput.value = "";
        chatImagePreview.replaceChildren();
        hide(chatImagePreview);

        chatCropInput.value = "";
        chatSymptomsInput.value = "";

        await loadChatConversations();

    } catch (error) {
        addChatMessage(
            "assistant",
            "Image analysis failed: " + error.message
        );

    } finally {
        hide(typing);
        chatIsSending = false;

        if (sendButton) sendButton.disabled = false;
        if (input) input.disabled = false;
        if (chatImageButton) chatImageButton.disabled = false;

        if (input) input.focus();
    }
}
if (chatImageButton) chatImageButton.disabled = false;

// =============================================
// AUTOMATIC AI PLANT TRACKING SCAN
// =============================================

function createTrackerScanControls() {
    const detail = document.getElementById("trackerPlantDetail");

    if (!detail || document.getElementById("trackerScanButton")) {
        return;
    }

    const toolbar = document.createElement("div");
    toolbar.id = "trackerScanToolbar";
    toolbar.style.margin = "16px 0";
    toolbar.style.display = "flex";
    toolbar.style.gap = "12px";
    toolbar.style.alignItems = "center";
    toolbar.style.flexWrap = "wrap";

    const scanButton = document.createElement("button");
    scanButton.id = "trackerScanButton";
    scanButton.type = "button";
    scanButton.className = "btn-analyze btn-small";
    scanButton.textContent = "📷 Scan New Leaf Photo";

    const fileInput = document.createElement("input");
    fileInput.id = "trackerScanFile";
    fileInput.type = "file";
    fileInput.accept = "image/jpeg,image/png,image/webp";
    fileInput.hidden = true;
    fileInput.capture = "environment";

    scanButton.addEventListener("click", () => {
        fileInput.click();
    });

    fileInput.addEventListener("change", async() => {
        const file = fileInput.files[0];
        const plantId = trackerState.selectedPlantId;

        if (!file || !plantId) return;

        if (!file.type.startsWith("image/")) {
            showError("Please select a valid leaf image.");
            fileInput.value = "";
            return;
        }

        if (file.size > 10 * 1024 * 1024) {
            showError("Image must be smaller than 10 MB.");
            fileInput.value = "";
            return;
        }

        const formData = new FormData();
        formData.append("file", file);

        scanButton.disabled = true;
        scanButton.textContent = "⏳ Analysing leaf...";

        try {
            const response = await authenticatedFetch(
                `/tracker/scan/${plantId}`, {
                    method: "POST",
                    body: formData
                }
            );

            const result = await response.json();

            console.log("PlantAI tracker scan:", result);

            // Refresh plant summary without leaving detail view
            const plantsResponse = await authenticatedFetch(
                "/tracker/plants"
            );

            const plantsData = await plantsResponse.json();

            trackerState.plants = plantsData.plants || [];

            updateTrackerStats();
            renderTrackerPlantsList();

            // Refresh selected plant timeline
            await fetchPlantProgress(plantId);

            showSuccess(
                "AI scan completed! Plant progress has been updated."
            );

        } catch (error) {
            console.error("Tracker scan failed:", error);
            showError(error.message || "Unable to analyse plant photo.");

        } finally {
            scanButton.disabled = false;
            scanButton.textContent = "📷 Scan New Leaf Photo";
            fileInput.value = "";
        }
    });

    toolbar.appendChild(scanButton);
    toolbar.appendChild(fileInput);

    detail.insertBefore(toolbar, detail.firstChild);
}

// Add scan controls whenever plant details are opened
const originalShowPlantDetail = showPlantDetail;

showPlantDetail = function(plantId) {
    originalShowPlantDetail(plantId);
    createTrackerScanControls();
};

// =====================================================
// PLANT CARE TRACKER FRONTEND
// =====================================================

async function loadPlantCareTracker(plantId) {
    const timeline = document.getElementById("trackerTimelineList");
    if (!timeline) return;

    let section = document.getElementById("plantCareSection");

    if (!section) {
        section = document.createElement("section");
        section.id = "plantCareSection";
        section.style.cssText =
            "background:#fff;padding:20px;border-radius:12px;margin:20px 0;border:1px solid #ddd;";

        section.innerHTML = `
            <h2>🌱 Plant Care Tracker</h2>
            <p>Record your daily plant care activities.</p>

            <form id="plantCareForm">
                <label>Care Activity</label>
                <select id="careType" required>
                    <option value="watering">Watering</option>
                    <option value="fertilizer">Fertilizer</option>
                    <option value="sunlight">Sunlight</option>
                    <option value="treatment">Disease Treatment</option>
                    <option value="other">Other</option>
                </select>

                <label>Description</label>
                <input id="careDescription" type="text"
                    placeholder="Enter activity description">

                <label>Quantity</label>
                <input id="careQuantity" type="text"
                    placeholder="Example: 500 ml">

                <label>Notes</label>
                <textarea id="careNotes"
                    placeholder="Additional notes"></textarea>

                <button type="submit" class="btn-analyze">
                    Save Care Activity
                </button>
            </form>

            <p id="careStatus"></p>

            <h3>Care History</h3>
            <div id="plantCareHistory">
                Loading care history...
            </div>
        `;

        timeline.insertAdjacentElement("afterend", section);

        document.getElementById("plantCareForm")
            .addEventListener("submit", async function(event) {
                event.preventDefault();

                const status = document.getElementById("careStatus");
                const button = this.querySelector("button");

                const payload = {
                    care_type: document.getElementById("careType").value,
                    description: document.getElementById("careDescription").value.trim(),
                    quantity: document.getElementById("careQuantity").value.trim(),
                    notes: document.getElementById("careNotes").value.trim()
                };

                button.disabled = true;
                status.textContent = "Saving care activity...";

                try {
                    await authenticatedFetch(
                        `/tracker/care/${trackerState.selectedPlantId}`, {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify(payload)
                        }
                    );

                    status.textContent = "Care activity saved successfully!";
                    this.reset();

                    await loadPlantCareHistory(
                        trackerState.selectedPlantId
                    );

                } catch (error) {
                    status.textContent = error.message;
                } finally {
                    button.disabled = false;
                }
            });
    }

    await loadPlantCareHistory(plantId);
    await loadPlantCareSummary(plantId);
    await loadPlantCareReminders(plantId);
    await loadSmartPlantCareSuggestions(plantId);
}


// LOAD CARE HISTORY

async function loadPlantCareHistory(plantId) {
    const container = document.getElementById("plantCareHistory");
    if (!container) return;

    container.textContent = "Loading care history...";

    try {
        const response = await authenticatedFetch(
            `/tracker/care/${plantId}`
        );

        const data = await response.json();

        container.replaceChildren();
        // Care History Filter
        const filter = document.createElement("select");

        filter.innerHTML = `
    <option value="all">All Activities</option>
    <option value="watering">Watering</option>
    <option value="fertilizer">Fertilizer</option>
    <option value="sunlight">Sunlight</option>
    <option value="treatment">Disease Treatment</option>
    <option value="other">Other</option>
`;

        filter.style.cssText =
            "padding:10px;margin-bottom:15px;border-radius:8px;border:1px solid #ccc;";

        container.appendChild(filter);

        if (!data.care_history || data.care_history.length === 0) {
            container.textContent = "No care activities recorded yet.";
            return;
        }

        data.care_history.forEach(record => {
            const card = document.createElement("div");
            card.dataset.careType = record.care_type;

            card.style.cssText =
                "padding:12px;margin:10px 0;background:#f0fdf4;border-radius:8px;border:1px solid #ddd;";

            const heading = document.createElement("h4");
            heading.textContent =
                record.care_type.charAt(0).toUpperCase() +
                record.care_type.slice(1);

            const description = document.createElement("p");
            description.textContent = record.description || "No description";

            const quantity = document.createElement("p");
            quantity.textContent = "Quantity: " + (record.quantity || "-");

            const notes = document.createElement("p");
            notes.textContent = "Notes: " + (record.notes || "-");

            const date = document.createElement("small");
            date.textContent = formatScanDate(record.recorded_at);

            card.append(heading, description, quantity, notes, date);

            const deleteButton = document.createElement("button");
            deleteButton.textContent = "🗑️ Delete";

            deleteButton.style.cssText =
                "background:#dc2626;color:white;padding:8px 14px;border:none;border-radius:6px;cursor:pointer;margin-top:10px;";

            deleteButton.addEventListener("click", async() => {
                const confirmed = confirm(
                    "Are you sure you want to delete this care activity?"
                );

                if (!confirmed) return;

                try {
                    const response = await authenticatedFetch(
                        `/tracker/care/${plantId}/${record.id}`, { method: "DELETE" }
                    );

                    if (!response.ok) {
                        throw new Error("Unable to delete care activity.");
                    }

                    alert("Care activity deleted successfully!");

                    await loadPlantCareHistory(plantId);
                    await loadPlantCareSummary(plantId);

                } catch (error) {
                    alert(error.message);
                }
            });

            card.appendChild(deleteButton);

            container.appendChild(card);
        });
        filter.addEventListener("change", () => {
            const selectedType = filter.value;

            container.querySelectorAll("[data-care-type]").forEach(card => {
                card.style.display =
                    selectedType === "all" ||
                    card.dataset.careType === selectedType ?
                    "" :
                    "none";
            });
        });

    } catch (error) {
        container.textContent = error.message;
    }
}
// =====================================================
// PLANT CARE SUMMARY DASHBOARD
// =====================================================

async function loadPlantCareSummary(plantId) {
    try {
        const response = await authenticatedFetch(
            `/tracker/care/${plantId}/summary`
        );

        if (!response.ok) {
            throw new Error("Unable to load care summary.");
        }

        const data = await response.json();

        let dashboard = document.getElementById("careSummaryDashboard");

        if (!dashboard) {
            dashboard = document.createElement("section");
            dashboard.id = "careSummaryDashboard";

            dashboard.style.cssText =
                "background:#fff;padding:20px;border-radius:12px;margin:20px 0;border:1px solid #ddd;";

            const careSection = document.getElementById("plantCareSection");

            if (!careSection) return;

            careSection.insertBefore(dashboard, careSection.firstChild);
        }

        const summary = data.activity_summary;

        const cards = [
            ["Total Activities", data.total_activities],
            ["Watering", summary.watering],
            ["Fertilizer", summary.fertilizer],
            ["Sunlight", summary.sunlight],
            ["Treatment", summary.treatment]
        ];

        dashboard.innerHTML = `
            <h3>📊 Plant Care Summary</h3>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px;">
                ${cards.map(([name, value]) => `
                    <div style="background:#f0fdf4;padding:16px;border-radius:10px;text-align:center;">
                        <h4>${name}</h4>
                        <h2>${value}</h2>
                    </div>
                `).join("")}
            </div>
            <p style="margin-top:15px;">
                Last Care Activity:
                ${data.last_care_date
                    ? new Date(data.last_care_date).toLocaleString()
                    : "No activities yet"}
            </p>
        `;

    } catch (error) {
        console.error("Care summary error:", error);
    }
}

// =====================================================
// PLANT CARE REMINDER DASHBOARD
// =====================================================

async function loadPlantCareReminders(plantId) {
    try {
        const response = await authenticatedFetch(
            `/tracker/reminders/${plantId}`
        );

        if (!response.ok) {
            throw new Error("Unable to load reminders.");
        }

        const data = await response.json();

        let section = document.getElementById(
            "plantCareReminderSection"
        );

        if (!section) {
            section = document.createElement("section");
            section.id = "plantCareReminderSection";

            section.style.cssText =
                "background:#fff;padding:20px;border-radius:12px;margin:20px 0;border:1px solid #ddd;";

            const careSection = document.getElementById(
                "plantCareSection"
            );

            if (!careSection) return;

            careSection.after(section);
        }

        section.innerHTML = `
            <h2>🔔 Plant Care Reminders</h2>
            <p>Schedule your next plant care activity.</p>

            <form id="plantReminderForm">
                <label>Care Activity</label>
                <select id="reminderCareType" required
                    style="display:block;width:100%;padding:10px;margin:8px 0 15px;">
                    <option value="watering">Watering</option>
                    <option value="fertilizer">Fertilizer</option>
                    <option value="sunlight">Sunlight</option>
                    <option value="treatment">Disease Treatment</option>
                    <option value="other">Other</option>
                </select>

                <label>Reminder Date and Time</label>
                <input
                    type="datetime-local"
                    id="reminderDate"
                    required
                    style="display:block;width:100%;padding:10px;margin:8px 0 15px;"
                >

                <label>Notes</label>
                <textarea
                    id="reminderNotes"
                    placeholder="Enter reminder notes"
                    style="display:block;width:100%;padding:10px;margin:8px 0 15px;"
                ></textarea>

                <button type="submit"
                    style="background:#166534;color:white;padding:12px 20px;border:0;border-radius:8px;cursor:pointer;">
                    Save Reminder
                </button>

                <p id="reminderStatus"></p>
            </form>

            <hr style="margin:20px 0;">

            <h3>📅 Scheduled Reminders</h3>
            <div id="plantReminderList"></div>
        `;

        const list = document.getElementById("plantReminderList");

        if (!data.reminders || data.reminders.length === 0) {
            list.textContent = "No reminders scheduled yet.";
        } else {
            data.reminders.forEach(reminder => {
                const card = document.createElement("div");

                const reminderDate = new Date(reminder.reminder_at);
                const isOverdue =
                    !reminder.is_completed &&
                    reminderDate < new Date();

                const status = reminder.is_completed
                    ? "Completed"
                    : isOverdue
                        ? "Overdue"
                        : "Upcoming";

                card.style.cssText =
                    "padding:14px;margin:10px 0;background:#f0fdf4;border-radius:10px;border:1px solid #ddd;";

                const heading = document.createElement("h4");
                heading.textContent =
                    reminder.care_type.charAt(0).toUpperCase() +
                    reminder.care_type.slice(1);

                const date = document.createElement("p");
                date.textContent = reminderDate.toLocaleString();

                const notes = document.createElement("p");
                notes.textContent = reminder.notes || "No notes";

                const statusText = document.createElement("strong");
                statusText.textContent = "Status: " + status;
                statusText.style.color = reminder.is_completed
                    ? "#15803d"
                    : isOverdue
                        ? "#dc2626"
                        : "#2563eb";

                card.append(heading, date, notes, statusText);

const deleteButton = document.createElement("button");

deleteButton.textContent = "🗑️ Delete Reminder";

deleteButton.style.cssText =
    "background:#dc2626;color:white;padding:9px 14px;border:0;border-radius:7px;cursor:pointer;margin-top:10px;";

deleteButton.addEventListener("click", async () => {
    if (!confirm("Are you sure you want to delete this reminder?")) {
        return;
    }

    try {
        const response = await authenticatedFetch(
            `/tracker/reminders/${plantId}/${reminder.id}`,
            { method: "DELETE" }
        );

        if (!response.ok) {
            throw new Error("Unable to delete reminder.");
        }

        await loadPlantCareReminders(plantId);

    } catch (error) {
        alert(error.message);
    }
});

card.appendChild(deleteButton);


if (!reminder.is_completed) {
    const completeButton = document.createElement("button");

    completeButton.textContent = "✓ Mark as Completed";

    completeButton.style.cssText =
        "background:#15803d;color:white;padding:9px 14px;border:0;border-radius:7px;cursor:pointer;margin-top:10px;";

    completeButton.addEventListener("click", async () => {
        if (!confirm("Mark this reminder as completed?")) {
            return;
        }

        try {
            const response = await authenticatedFetch(
                `/tracker/reminders/${plantId}/${reminder.id}/complete`,
                { method: "PATCH" }
            );

            if (!response.ok) {
                throw new Error("Unable to complete reminder.");
            }

            await loadPlantCareReminders(plantId);

        } catch (error) {
            alert(error.message);
        }
    });

    card.appendChild(completeButton);
}

                list.appendChild(card);
            });
        }

        document.getElementById("plantReminderForm")
            .addEventListener("submit", async function(event) {
                event.preventDefault();

                const status = document.getElementById(
                    "reminderStatus"
                );

                const dateValue = document.getElementById(
                    "reminderDate"
                ).value;

                if (!dateValue) return;

                status.textContent = "Saving reminder...";

                try {
                    const saveResponse = await authenticatedFetch(
                        `/tracker/reminders/${plantId}`,
                        {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify({
                                care_type: document.getElementById(
                                    "reminderCareType"
                                ).value,
                                reminder_at: new Date(
                                    dateValue
                                ).toISOString(),
                                notes: document.getElementById(
                                    "reminderNotes"
                                ).value
                            })
                        }
                    );

                    if (!saveResponse.ok) {
                        throw new Error("Unable to save reminder.");
                    }

                    status.textContent =
                        "Reminder saved successfully!";

                    await loadPlantCareReminders(plantId);

                } catch (error) {
                    status.textContent = error.message;
                }
            });

    } catch (error) {
        console.error("Plant reminder error:", error);
    }
}

// SMART PLANT CARE SUGGESTIONS

async function loadSmartPlantCareSuggestions(plantId) {
    const escapeHtml = (value) => {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
};
    const timeline = document.getElementById("trackerTimelineList");
    if (!timeline) return;

    let section = document.getElementById("smartPlantCareSection");

    if (!section) {
        section = document.createElement("section");
        section.id = "smartPlantCareSection";
        section.style.cssText =
            "background:#fff;padding:20px;border-radius:12px;margin:20px 0;";

        timeline.after(section);
    }

    section.innerHTML = `
        <h2>Smart Plant Care Suggestions</h2>
        <p>Loading personalized plant care suggestions...</p>
    `;

    try {
        const response = await authenticatedFetch(
            `/tracker/suggestions/${plantId}`
        );

        if (!response.ok) {
            throw new Error("Unable to load plant care suggestions.");
        }

        const data = await response.json();

        const suggestions = data.suggestions || {};

        const categories = [
            ["causes", "Possible Causes"],
            ["symptoms", "Symptoms to Check"],
            ["organic_treatment", "Organic Treatment"],
            ["fertilizers", "Fertilizer Guidance"],
            ["prevention", "Prevention"]
        ];

        let html = `
            <h2>Smart Plant Care Suggestions</h2>
            <p><strong>Plant:</strong> ${escapeHtml(data.plant_name || "Unknown")}</p>
            <p><strong>Diagnosis:</strong> ${escapeHtml(data.diagnosis || "Not available")}</p>
            <p><strong>Confidence:</strong> ${
                Number.isFinite(Number(data.confidence_score))
                    ? Number(data.confidence_score).toFixed(2) + "%"
                    : "Not available"
            }</p>
        `;

        if (data.message) {
            html += `<p>${escapeHtml(data.message)}</p>`;
        }

        for (const [key, title] of categories) {
            const items = suggestions[key];

            if (Array.isArray(items) && items.length > 0) {
                html += `
                    <div style="margin-top:15px;">
                        <h3>${title}</h3>
                        <ul>
                            ${items.map(item =>
                                `<li>${escapeHtml(String(item))}</li>`
                            ).join("")}
                        </ul>
                    </div>
                `;
            }
        }

        if (suggestions.guidance_note) {
            html += `
                <p><strong>Guidance note:</strong>
                ${escapeHtml(suggestions.guidance_note)}</p>
            `;
        }

        if (Array.isArray(data.suggestions) && data.suggestions.length > 0) {
            html += `
                <h3>Additional Recommendations</h3>
                <ul>
                    ${data.suggestions.map(item =>
                        `<li>${escapeHtml(String(item))}</li>`
                    ).join("")}
                </ul>
            `;
        }

        if (data.care_history?.length) {
            html += `
                <h3>Recent Care Activity</h3>
                <ul>
                    ${data.care_history.map(record => `
                        <li>
                            ${escapeHtml(record.care_type || "Care")}
                            ${record.description
                                ? " — " + escapeHtml(record.description)
                                : ""}
                        </li>
                    `).join("")}
                </ul>
            `;
        }

        section.innerHTML = html;

    } catch (error) {
        section.innerHTML = `
            <h2>Smart Plant Care Suggestions</h2>
            <p>${escapeHtml(error.message)}</p>
        `;
        console.error("Smart suggestions error:", error);
    }
}

// ============================================================
// FARMER COMMUNITY: feed, follows and private messages
// ============================================================
function communityEscapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[char]);
}

let communityFeedScope = "all";
let communityChatFarmerId = null;
let communityChatRefresh = null;

function communityNode(id) { return document.getElementById(id); }

function communityAvatar(name, photo) {
    if (photo) return '<img class="community-avatar" src="' + communityEscapeHtml(photo) + '" alt="">';
    const initial = (name || "F").trim().charAt(0).toUpperCase();
    return '<span class="community-avatar community-avatar-fallback">' + communityEscapeHtml(initial) + '</span>';
}

function communityDate(value) {
    try { return new Date(value).toLocaleString(); } catch (_) { return ""; }
}

function setCommunityTab(tab) {
    document.querySelectorAll("[data-community-tab]").forEach(b => b.classList.toggle("active", b.dataset.communityTab === tab));
    ["feed", "discover", "groups", "messages", "marketplace", "market-insights", "weather", "early-warning", "treatment"].forEach(name => {
        const panel = communityNode("community" + name.charAt(0).toUpperCase() + name.slice(1) + "Panel");
        if (panel) panel.classList.toggle("hidden", name !== tab);
    });
    if (tab === "feed") loadCommunityFeed();
    if (tab === "discover") searchCommunityFarmers();
    if (tab === "groups") loadFarmerGroups();
    if (tab === "messages") loadCommunityInbox();
    if (tab === "marketplace") loadMarketplaceListings();
    if (tab === "market-insights") loadMarketInsights();
    if (tab === "weather") loadWeatherAdvisory();
    if (tab === "early-warning") loadEarlyWarning();
    if (tab === "treatment") loadTreatmentCatalog();
}

async function loadCommunityFeed() {
    const list = communityNode("communityFeedList");
    if (!list) return;
    list.innerHTML = '<p class="community-empty">Loading farmer posts...</p>';
    try {
        const response = await authenticatedFetch("/community/feed?scope=" + encodeURIComponent(communityFeedScope));
        const data = await response.json();
        if (!data.posts.length) {
            list.innerHTML = '<div class="community-empty-card"><div>🌱</div><h3>Be the first to share</h3><p>Post a crop update, ask a farming question or share something useful with the community.</p></div>';
            return;
        }
        list.innerHTML = data.posts.map(post => `
            <article class="community-post" data-post-id="${post.id}">
                <div class="community-post-author">${communityAvatar(post.author, post.profile_photo)}<div><strong>${communityEscapeHtml(post.author)}</strong><small>${communityEscapeHtml(communityDate(post.created_at))}</small></div></div>
                <p class="community-post-text">${communityEscapeHtml(post.content)}</p>
                ${post.image_url ? '<img class="community-post-image" src="' + communityEscapeHtml(post.image_url) + '" alt="Crop shared by farmer" loading="lazy">' : ""}
                <div class="community-post-actions"><button type="button" data-like-post="${post.id}" class="${post.liked_by_me ? "liked" : ""}">♥ <span>${post.likes_count}</span> Likes</button><span>💬 ${post.comments_count} comments</span></div>
                <div class="community-comments">${(post.comments || []).map(c => '<p><strong>' + communityEscapeHtml(c.author) + ':</strong> ' + communityEscapeHtml(c.content) + '</p>').join("")}</div>
                <form class="community-comment-form" data-comment-post="${post.id}"><input name="comment" maxlength="1200" placeholder="Write a helpful comment..." required><button type="submit">Comment</button></form>
            </article>`).join("");
    } catch (error) { list.innerHTML = '<p class="community-error">' + communityEscapeHtml(error.message) + '</p>'; }
}

async function searchCommunityFarmers() {
    const list = communityNode("communityFarmerList");
    if (!list) return;
    const q = communityNode("communityFarmerSearch")?.value.trim() || "";
    const district = communityNode("communityDistrictSearch")?.value.trim() || "";
    const state = communityNode("communityStateSearch")?.value.trim() || "";
    list.innerHTML = '<p class="community-empty">Finding farmers...</p>';
    try {
        const params = new URLSearchParams({ q, district, state });
        const response = await authenticatedFetch("/community/farmers?" + params.toString());
        const data = await response.json();
        if (!data.farmers.length) { list.innerHTML = '<p class="community-empty">No farmers found yet. Invite another farmer to join PlantAI.</p>'; return; }
        list.innerHTML = data.farmers.map(f => `
            <article class="community-person">${communityAvatar(f.name, f.profile_photo)}<div class="community-person-info"><strong>${communityEscapeHtml(f.name)}</strong><small>${[f.district, f.state].filter(Boolean).map(communityEscapeHtml).join(", ") || "Location not added"} · ${f.connected ? "Connected farmer" : f.follows_me ? "Follows you" : f.following ? "Following" : "PlantAI farmer"}</small></div>
            <button type="button" class="community-follow-button ${f.following ? "following" : ""}" data-follow-farmer="${f.id}">${f.following ? "Following" : "Follow"}</button>
            ${f.connected ? '<button type="button" class="community-chat-open" data-open-chat="' + f.id + '" data-farmer-name="' + communityEscapeHtml(f.name) + '">Message</button>' : ""}</article>`).join("");
    } catch (error) { list.innerHTML = '<p class="community-error">' + communityEscapeHtml(error.message) + '</p>'; }
}

async function loadCommunityInbox() {
    const list = communityNode("communityInboxList");
    if (!list) return;
    try {
        const response = await authenticatedFetch("/community/connections");
        const data = await response.json();
        if (!data.connections.length) {
            list.innerHTML = '<p class="community-empty">No connections yet. Follow farmers and connect when they follow you back.</p>';
            return;
        }
        list.innerHTML = data.connections.map(f => '<button type="button" class="community-inbox-person ' + (communityChatFarmerId === f.id ? "active" : "") + '" data-open-chat="' + f.id + '" data-farmer-name="' + communityEscapeHtml(f.name) + '">' + communityAvatar(f.name, f.profile_photo) + '<span>' + communityEscapeHtml(f.name) + '</span></button>').join("");
    } catch (error) { list.innerHTML = '<p class="community-error">' + communityEscapeHtml(error.message) + '</p>'; }
}

async function openCommunityChat(farmerId, farmerName) {
    communityChatFarmerId = Number(farmerId);
    const header = communityNode("communityChatHeader");
    const messages = communityNode("communityChatMessages");
    const form = communityNode("communityMessageForm");
    header.textContent = "Chat with " + farmerName;
    communityNode("communityMessageInput").disabled = false;
    form.querySelector("button").disabled = false;
    await loadCommunityMessages();
    loadCommunityInbox();
    if (communityChatRefresh) clearInterval(communityChatRefresh);
    communityChatRefresh = setInterval(loadCommunityMessages, 10000);
}

async function loadCommunityMessages() {
    if (!communityChatFarmerId) return;
    const box = communityNode("communityChatMessages");
    try {
        const response = await authenticatedFetch("/community/messages/" + communityChatFarmerId);
        const data = await response.json();
        box.innerHTML = data.messages.map(m => '<div class="community-bubble ' + (m.sender_id === currentUser?.id ? "mine" : "theirs") + '"><p>' + communityEscapeHtml(m.content) + '</p><small>' + communityEscapeHtml(communityDate(m.created_at)) + '</small></div>').join("");
        box.scrollTop = box.scrollHeight;
    } catch (error) { box.innerHTML = '<p class="community-error">' + communityEscapeHtml(error.message) + '</p>'; }
}

document.addEventListener("click", async event => {
    const tab = event.target.closest("[data-community-tab]");
    if (tab) { setCommunityTab(tab.dataset.communityTab); return; }
    const scope = event.target.closest("[data-feed-scope]");
    if (scope) {
        communityFeedScope = scope.dataset.feedScope;
        document.querySelectorAll("[data-feed-scope]").forEach(b => b.classList.toggle("active", b === scope));
        loadCommunityFeed(); return;
    }
    const like = event.target.closest("[data-like-post]");
    if (like) {
        try { await authenticatedFetch("/community/posts/" + like.dataset.likePost + "/like", {method:"POST"}); await loadCommunityFeed(); }
        catch (error) { alert(error.message); }
        return;
    }
    const follow = event.target.closest("[data-follow-farmer]");
    if (follow) {
        try { await authenticatedFetch("/community/farmers/" + follow.dataset.followFarmer + "/follow", {method:"POST"}); await searchCommunityFarmers(); }
        catch (error) { alert(error.message); }
        return;
    }
    const chat = event.target.closest("[data-open-chat]");
    if (chat) {
        document.querySelector('[data-community-tab="messages"]')?.click();
        await openCommunityChat(chat.dataset.openChat, chat.dataset.farmerName);
    }
});

document.addEventListener("submit", async event => {
    if (event.target.id === "communityPostForm") {
        event.preventDefault();
        const status = communityNode("communityPostStatus");
        const text = communityNode("communityPostText").value.trim();
        const file = communityNode("communityPostPhoto").files[0];
        if (!text && !file) { status.textContent = "Write a message or choose a crop photo first."; return; }
        const button = event.target.querySelector('button[type="submit"]');
        button.disabled = true; status.textContent = "Sharing your post...";
        try {
            if (file) {
                const form = new FormData(); form.append("caption", text); form.append("file", file);
                await authenticatedFetch("/community/posts/photo", {method:"POST", body:form});
            } else {
                await authenticatedFetch("/community/posts", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({content:text})});
            }
            event.target.reset(); communityNode("communityPhotoName").textContent = "No photo selected"; status.textContent = "Your post is shared!";
            await loadCommunityFeed();
        } catch (error) { status.textContent = error.message; }
        finally { button.disabled = false; }
    }
    if (event.target.matches("[data-comment-post]")) {
        event.preventDefault();
        const form = event.target; const input = form.querySelector("input");
        try {
            await authenticatedFetch("/community/posts/" + form.dataset.commentPost + "/comments", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({content:input.value.trim()})});
            await loadCommunityFeed();
        } catch (error) { alert(error.message); }
    }
    if (event.target.id === "communityMessageForm") {
        event.preventDefault();
        if (!communityChatFarmerId) return;
        const input = communityNode("communityMessageInput"); const content = input.value.trim();
        if (!content) return;
        try {
            await authenticatedFetch("/community/messages/" + communityChatFarmerId, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({content})});
            input.value = ""; await loadCommunityMessages(); await loadCommunityInbox();
        } catch (error) { alert(error.message); }
    }
});

communityNode("communitySearchButton")?.addEventListener("click", searchCommunityFarmers);
communityNode("communityFarmerSearch")?.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); searchCommunityFarmers(); } });
communityNode("communityDistrictSearch")?.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); searchCommunityFarmers(); } });
communityNode("communityStateSearch")?.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); searchCommunityFarmers(); } });
communityNode("communityPostPhoto")?.addEventListener("change", e => { communityNode("communityPhotoName").textContent = e.target.files[0]?.name || "No photo selected"; });


// ============================================================
// CROP GROUPS: browse, join and discuss
// ============================================================
let activeFarmerGroupId = null;

async function loadFarmerGroups() {
    const grid = communityNode("communityGroupGrid");
    if (!grid) return;
    grid.innerHTML = '<p class="community-empty">Loading crop groups...</p>';
    try {
        const response = await authenticatedFetch("/community/groups");
        const data = await response.json();
        grid.innerHTML = data.groups.map(group => `
            <article class="community-group-card">
                <div class="community-group-icon">${group.crop === "Rice" ? "🌾" : group.crop === "Tomato" ? "🍅" : group.crop === "Sugarcane" ? "🎋" : group.crop === "Cotton" ? "🌿" : group.crop === "Maize" ? "🌽" : group.crop === "Fruits" ? "🍎" : group.crop === "Organic" ? "🌱" : "🥬"}</div>
                <div class="community-group-copy"><span>${communityEscapeHtml(group.crop)}</span><h3>${communityEscapeHtml(group.name)}</h3><p>${communityEscapeHtml(group.description)}</p><small>👥 ${group.members_count} members</small></div>
                <button type="button" class="community-group-join ${group.joined ? "joined" : ""}" data-group-action="${group.id}" data-joined="${group.joined}">${group.joined ? "Open group" : "Join group"}</button>
            </article>`).join("");
        if (!data.groups.length) grid.innerHTML = '<p class="community-empty">No groups available yet.</p>';
    } catch (error) {
        grid.innerHTML = '<p class="community-error">' + communityEscapeHtml(error.message) + '</p>';
    }
}

async function openFarmerGroup(groupId) {
    const response = await authenticatedFetch("/community/groups/" + groupId + "/posts");
    const data = await response.json();
    activeFarmerGroupId = Number(groupId);
    const grid = communityNode("communityGroupGrid");
    const room = communityNode("communityGroupRoom");
    const selected = document.querySelector('[data-group-action="' + groupId + '"]')?.closest(".community-group-card");
    const groupName = selected?.querySelector("h3")?.textContent || "Crop group";
    const groupDesc = selected?.querySelector(".community-group-copy p")?.textContent || "";
    communityNode("communityGroupRoomTitle").textContent = groupName;
    communityNode("communityGroupRoomDescription").textContent = groupDesc;
    grid.classList.add("hidden");
    room.classList.remove("hidden");
    renderFarmerGroupPosts(data.posts);
}

function renderFarmerGroupPosts(posts) {
    const box = communityNode("communityGroupPosts");
    if (!posts.length) {
        box.innerHTML = '<div class="community-empty-card"><div>🌱</div><h3>Start the first discussion</h3><p>Ask a crop question or share a useful tip with this group.</p></div>';
        return;
    }
    box.innerHTML = posts.map(post => '<article class="community-group-post"><div class="community-post-author"><span class="community-avatar community-avatar-fallback">🌱</span><div><strong>' + communityEscapeHtml(post.author) + '</strong><small>' + communityEscapeHtml(communityDate(post.created_at)) + '</small></div></div><p>' + communityEscapeHtml(post.content) + '</p></article>').join("");
}

document.addEventListener("click", async event => {
    const groupButton = event.target.closest("[data-group-action]");
    if (groupButton) {
        const id = groupButton.dataset.groupAction;
        try {
            if (groupButton.dataset.joined !== "true") {
                await authenticatedFetch("/community/groups/" + id + "/join", {method:"POST"});
                await loadFarmerGroups();
                const updated = document.querySelector('[data-group-action="' + id + '"]');
                if (updated) updated.dataset.joined = "true";
            }
            await openFarmerGroup(id);
        } catch (error) { alert(error.message); }
        return;
    }
    if (event.target.closest("#communityBackToGroups")) {
        activeFarmerGroupId = null;
        communityNode("communityGroupRoom").classList.add("hidden");
        communityNode("communityGroupGrid").classList.remove("hidden");
        loadFarmerGroups();
    }
});

document.addEventListener("submit", async event => {
    if (event.target.id !== "communityGroupPostForm") return;
    event.preventDefault();
    if (!activeFarmerGroupId) return;
    const input = communityNode("communityGroupPostText");
    const status = communityNode("communityGroupPostStatus");
    const button = event.target.querySelector('button[type="submit"]');
    const content = input.value.trim();
    if (!content) return;
    button.disabled = true;
    status.textContent = "Publishing discussion...";
    try {
        await authenticatedFetch("/community/groups/" + activeFarmerGroupId + "/posts", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({content})});
        input.value = "";
        status.textContent = "Discussion posted.";
        const response = await authenticatedFetch("/community/groups/" + activeFarmerGroupId + "/posts");
        renderFarmerGroupPosts((await response.json()).posts);
    } catch (error) { status.textContent = error.message; }
    finally { button.disabled = false; }
});


// ============================================================
// FARMER MARKETPLACE: browse, publish and manage listings
// ============================================================
let marketplaceMineOnly = false;

function marketplaceMoney(value) {
    return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(Number(value || 0));
}

async function loadMarketplaceListings() {
    const grid = communityNode("marketplaceListingGrid");
    if (!grid) return;
    grid.innerHTML = '<p class="community-empty">Loading marketplace listings...</p>';
    try {
        const params = new URLSearchParams({
            q: communityNode("marketplaceSearch")?.value.trim() || "",
            category: communityNode("marketplaceCategory")?.value || "",
            district: communityNode("marketplaceDistrict")?.value.trim() || "",
            mine: marketplaceMineOnly ? "true" : "false"
        });
        const response = await authenticatedFetch("/community/marketplace/listings?" + params.toString());
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load marketplace listings.");
        if (!data.listings.length) {
            grid.innerHTML = '<div class="community-empty-card"><div>🧺</div><h3>No listings found</h3><p>Try another filter or create the first listing in your community.</p></div>';
            return;
        }
        grid.innerHTML = data.listings.map(item => `
            <article class="marketplace-card">
                <div class="marketplace-card-top"><span class="marketplace-category-tag">${communityEscapeHtml(item.category)}</span><small>${communityEscapeHtml(communityDate(item.created_at))}</small></div>
                <h3>${communityEscapeHtml(item.title)}</h3>
                <p class="marketplace-description">${communityEscapeHtml(item.description)}</p>
                <div class="marketplace-price">${marketplaceMoney(item.price)}</div>
                <div class="marketplace-quantity">Available: <strong>${communityEscapeHtml(item.quantity)} ${communityEscapeHtml(item.unit)}</strong></div>
                <div class="marketplace-location">📍 ${communityEscapeHtml([item.district, item.state].filter(Boolean).join(", ") || "Location not added")}</div>
                <div class="marketplace-seller">${communityAvatar(item.seller_name, item.seller_photo)}<div><strong>${communityEscapeHtml(item.seller_name)}</strong><small>Seller</small></div></div>
                <div class="marketplace-card-actions">
                    ${item.is_mine ? '<button type="button" class="marketplace-remove" data-remove-listing="' + item.id + '">Remove listing</button>' : (item.connected ? '<button type="button" class="community-chat-open" data-open-chat="' + item.seller_id + '" data-farmer-name="' + communityEscapeHtml(item.seller_name) + '">Message seller</button>' : '<button type="button" class="community-follow-button ' + (item.following ? 'following' : '') + '" data-market-follow="' + item.seller_id + '">' + (item.following ? 'Following' : 'Follow seller') + '</button>')}
                </div>
            </article>`).join("");
    } catch (error) {
        grid.innerHTML = '<p class="community-error">' + communityEscapeHtml(error.message) + '</p>';
    }
}

communityNode("marketplaceCreateToggle")?.addEventListener("click", () => {
    const form = communityNode("marketplaceListingForm");
    form.classList.toggle("hidden");
    communityNode("marketplaceCreateToggle").textContent = form.classList.contains("hidden") ? "＋ Create listing" : "Close form";
});
communityNode("marketplaceSearchButton")?.addEventListener("click", () => {
    marketplaceMineOnly = false;
    loadMarketplaceListings();
});
communityNode("marketplaceMyListings")?.addEventListener("click", () => {
    marketplaceMineOnly = !marketplaceMineOnly;
    communityNode("marketplaceMyListings").classList.toggle("active", marketplaceMineOnly);
    loadMarketplaceListings();
});
["marketplaceSearch", "marketplaceDistrict"].forEach(id => communityNode(id)?.addEventListener("keydown", event => {
    if (event.key === "Enter") { event.preventDefault(); marketplaceMineOnly = false; loadMarketplaceListings(); }
}));
communityNode("marketplaceCategory")?.addEventListener("change", () => {
    marketplaceMineOnly = false;
    loadMarketplaceListings();
});

communityNode("marketplaceListingForm")?.addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.target;
    const status = communityNode("marketplaceFormStatus");
    const button = form.querySelector('button[type="submit"]');
    const values = Object.fromEntries(new FormData(form).entries());
    values.quantity = Number(values.quantity);
    values.price = Number(values.price);
    button.disabled = true;
    status.textContent = "Publishing your listing...";
    try {
        const response = await authenticatedFetch("/community/marketplace/listings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(values)
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not publish listing.");
        form.reset();
        status.textContent = "Your listing is now live.";
        marketplaceMineOnly = true;
        await loadMarketplaceListings();
    } catch (error) {
        status.textContent = error.message;
    } finally {
        button.disabled = false;
    }
});

document.addEventListener("click", async event => {
    const remove = event.target.closest("[data-remove-listing]");
    if (remove) {
        if (!confirm("Remove this marketplace listing?")) return;
        remove.disabled = true;
        try {
            const response = await authenticatedFetch("/community/marketplace/listings/" + remove.dataset.removeListing, { method: "DELETE" });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || "Could not remove listing.");
            await loadMarketplaceListings();
        } catch (error) {
            alert(error.message);
            remove.disabled = false;
        }
        return;
    }
    const follow = event.target.closest("[data-market-follow]");
    if (follow) {
        follow.disabled = true;
        try {
            await authenticatedFetch("/community/farmers/" + follow.dataset.marketFollow + "/follow", { method: "POST" });
            await loadMarketplaceListings();
        } catch (error) {
            alert(error.message);
            follow.disabled = false;
        }
    }
});


// ============================================================
// MARKET INSIGHTS: live mandi reports and transparent trend estimate
// ============================================================
function marketRupees(value) {
    return "₹" + Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

async function loadMarketInsights() {
    const status = communityNode("marketInsightsStatus");
    const rows = communityNode("marketPriceRows");
    if (!status || !rows) return;
    const commodity = communityNode("marketCommodity")?.value.trim() || "Tomato";
    const state = communityNode("marketState")?.value.trim() || "";
    const district = communityNode("marketInsightDistrict")?.value.trim() || "";
    status.textContent = "Fetching reported mandi prices. This may take a few seconds...";
    rows.innerHTML = '<tr><td colspan="6">Loading reported market data...</td></tr>';
    communityNode("marketInsightsSummary").innerHTML = "";
    communityNode("marketTrendChart").innerHTML = '<p class="community-empty">Preparing recent price trend...</p>';
    communityNode("marketForecastCard").innerHTML = '<p class="community-empty">Checking whether enough reported data is available...</p>';
    try {
        const params = new URLSearchParams({ commodity, state, district });
        const response = await authenticatedFetch("/community/market-insights?" + params.toString());
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load mandi prices.");
        if (!data.prices.length) {
            status.textContent = data.message || "No recent prices found. Try another crop or district.";
            rows.innerHTML = '<tr><td colspan="6">No reported market prices for these filters.</td></tr>';
            communityNode("marketLatestDate").textContent = "";
            communityNode("marketTrendChart").innerHTML = '<p class="community-empty">No historical observations available.</p>';
            communityNode("marketForecastCard").innerHTML = '<p class="community-empty">No estimate can be calculated without sufficient reported data.</p>';
            return;
        }
        const values = data.prices.map(item => Number(item.modal_price)).filter(Number.isFinite);
        const average = values.reduce((sum, value) => sum + value, 0) / values.length;
        const low = Math.min(...values);
        const high = Math.max(...values);
        communityNode("marketInsightsSummary").innerHTML = `
            <article class="market-summary-card"><span>MARKETS REPORTING</span><strong>${data.prices.length}</strong><small>Available records</small></article>
            <article class="market-summary-card"><span>AVERAGE MODAL PRICE</span><strong>${marketRupees(average)}</strong><small>Per quintal</small></article>
            <article class="market-summary-card"><span>LOWEST MODAL PRICE</span><strong>${marketRupees(low)}</strong><small>Among returned markets</small></article>
            <article class="market-summary-card"><span>HIGHEST MODAL PRICE</span><strong>${marketRupees(high)}</strong><small>Among returned markets</small></article>`;
        communityNode("marketLatestDate").textContent = data.latest_report_date ? "Latest report: " + communityEscapeHtml(data.latest_report_date) : "";
        rows.innerHTML = data.prices.map(item => `
            <tr><td>${communityEscapeHtml(item.market || "—")}</td><td>${communityEscapeHtml(item.district || "—")}</td>
            <td>${item.min_price == null ? "—" : marketRupees(item.min_price)}</td>
            <td><strong>${marketRupees(item.modal_price)}</strong></td>
            <td>${item.max_price == null ? "—" : marketRupees(item.max_price)}</td>
            <td>${communityEscapeHtml(item.date || "—")}</td></tr>`).join("");
        if (data.history && data.history.length) {
            const max = Math.max(...data.history.map(point => Number(point.average_modal_price)), 1);
            communityNode("marketTrendChart").innerHTML = data.history.map(point => {
                const amount = Number(point.average_modal_price);
                const width = Math.max(3, amount / max * 100);
                return `<div class="market-trend-row"><span>${communityEscapeHtml(point.date.slice(5))}</span><div class="market-trend-track"><i style="width:${width}%"></i></div><strong>${marketRupees(amount)}</strong></div>`;
            }).join("");
        } else {
            communityNode("marketTrendChart").innerHTML = '<p class="community-empty">Historical daily reports are not available for this selection.</p>';
        }
        if (data.forecast) {
            const trendLabel = data.forecast.trend === "rising" ? "Rising trend ↗" : data.forecast.trend === "falling" ? "Falling trend ↘" : "Mostly stable →";
            communityNode("marketForecastCard").innerHTML = `
                <span class="market-forecast-trend">${trendLabel}</span>
                <strong class="market-forecast-price">${marketRupees(data.forecast.estimated_modal_price)}</strong>
                <small>Estimated modal price per quintal around ${communityEscapeHtml(data.forecast.target_date || "7 days from now")}</small>
                <p>${communityEscapeHtml(data.forecast.method)}. Based on ${Number(data.forecast.observations)} reported daily observations.</p>
                <p class="market-forecast-warning">${communityEscapeHtml(data.forecast.confidence)}. This is not a guaranteed market price.</p>`;
        } else {
            communityNode("marketForecastCard").innerHTML = '<p class="community-empty">Not enough recent daily reports to calculate a trend estimate. At least five reported days are required.</p>';
        }
        status.textContent = "Loaded " + data.prices.length + " reported mandi records for " + data.commodity + ".";
    } catch (error) {
        status.textContent = error.message;
        rows.innerHTML = '<tr><td colspan="6">Market price service could not be reached.</td></tr>';
        communityNode("marketTrendChart").innerHTML = '<p class="community-empty">Try again later.</p>';
        communityNode("marketForecastCard").innerHTML = '<p class="community-empty">Estimate unavailable while market data is offline.</p>';
    }
}

communityNode("marketInsightsForm")?.addEventListener("submit", event => {
    event.preventDefault();
    loadMarketInsights();
});


// ============================================================
// WEATHER-BASED FARMING ADVISORY
// ============================================================
function weatherIcon(code) {
    if ([0, 1].includes(Number(code))) return "☀️";
    if ([2, 3].includes(Number(code))) return "☁️";
    if ([45, 48].includes(Number(code))) return "🌫️";
    if ([51, 53, 55, 56, 57].includes(Number(code))) return "🌦️";
    if ([61, 63, 65, 66, 67, 80, 81, 82].includes(Number(code))) return "🌧️";
    if ([95, 96, 99].includes(Number(code))) return "⛈️";
    if ([71, 73, 75, 77, 85, 86].includes(Number(code))) return "❄️";
    return "🌤️";
}

async function loadWeatherAdvisory() {
    const status = communityNode("weatherAdvisoryStatus");
    if (!status) return;
    const location = communityNode("weatherLocation")?.value.trim() || "";
    const crop = communityNode("weatherCrop")?.value || "General";
    if (!location) {
        status.textContent = "Enter your district or nearest town, then select Get weather advisory.";
        return;
    }
    status.textContent = "Finding your location and loading the 7-day forecast...";
    communityNode("weatherCurrentSummary").innerHTML = "";
    communityNode("weatherAlertList").innerHTML = "";
    communityNode("weatherForecastGrid").innerHTML = '<p class="community-empty">Loading forecast...</p>';
    try {
        const params = new URLSearchParams({ location, crop });
        const response = await authenticatedFetch("/community/weather-advisory?" + params.toString());
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load weather advisory.");
        const current = data.current || {};
        const placeName = [data.location?.name, data.location?.admin1, data.location?.country].filter(Boolean).join(", ");
        communityNode("weatherCurrentSummary").innerHTML = `
            <article class="weather-current-card weather-current-main"><span>📍 ${communityEscapeHtml(placeName)}</span><strong>${current.temperature_c == null ? "—" : Number(current.temperature_c).toFixed(1) + "°C"}</strong><small>${communityEscapeHtml(current.condition || "Weather unavailable")}</small></article>
            <article class="weather-current-card"><span>FEELS LIKE</span><strong>${current.feels_like_c == null ? "—" : Number(current.feels_like_c).toFixed(1) + "°C"}</strong><small>Apparent temperature</small></article>
            <article class="weather-current-card"><span>HUMIDITY</span><strong>${current.humidity_percent == null ? "—" : current.humidity_percent + "%"}</strong><small>Relative humidity</small></article>
            <article class="weather-current-card"><span>WIND</span><strong>${current.wind_kmh == null ? "—" : Number(current.wind_kmh).toFixed(1) + " km/h"}</strong><small>Current wind speed</small></article>
            <article class="weather-current-card"><span>RAINFALL</span><strong>${current.rainfall_mm == null ? "—" : Number(current.rainfall_mm).toFixed(1) + " mm"}</strong><small>Current precipitation</small></article>`;
        const alerts = [];
        if (data.alerts?.rain) alerts.push('<span class="weather-alert-chip rain">🌧️ High rain probability in the 7-day forecast</span>');
        if (data.alerts?.heat) alerts.push('<span class="weather-alert-chip heat">🌡️ High temperature (38°C or above) expected</span>');
        communityNode("weatherAlertList").innerHTML = alerts.join("") || '<span class="weather-alert-chip calm">✓ No high rain-probability or heat threshold alert in this forecast</span>';
        communityNode("weatherIrrigationLevel").textContent = data.advisories?.irrigation?.level || "Unavailable";
        communityNode("weatherIrrigationText").textContent = data.advisories?.irrigation?.message || "No advisory available.";
        communityNode("weatherDiseaseLevel").textContent = data.advisories?.disease_weather_risk?.level || "Unavailable";
        communityNode("weatherDiseaseText").textContent = data.advisories?.disease_weather_risk?.message || "No advisory available.";
        communityNode("weatherTimezone").textContent = data.location?.timezone || "";
        communityNode("weatherForecastGrid").innerHTML = (data.daily || []).map(day => `
            <article class="weather-day-card">
                <span class="weather-day-date">${communityEscapeHtml(day.date)}</span>
                <span class="weather-day-icon">${weatherIcon(day.weather_code)}</span>
                <strong>${day.temperature_max == null ? "—" : Math.round(day.temperature_max) + "°"} <small>/ ${day.temperature_min == null ? "—" : Math.round(day.temperature_min) + "°"}</small></strong>
                <span class="weather-day-condition">${communityEscapeHtml(day.condition || "—")}</span>
                <span class="weather-day-rain">💧 ${day.rain_probability == null ? "—" : day.rain_probability + "%"} rain chance</span>
                <span class="weather-day-rainfall">${day.rainfall_mm == null ? "—" : Number(day.rainfall_mm).toFixed(1) + " mm"} expected</span>
            </article>`).join("");
        status.textContent = "Forecast loaded for " + placeName + ". Crop selected: " + crop + ".";
    } catch (error) {
        status.textContent = error.message;
        communityNode("weatherForecastGrid").innerHTML = '<p class="community-empty">Forecast unavailable. Check the location name or try again later.</p>';
    }
}

communityNode("weatherAdvisoryForm")?.addEventListener("submit", event => {
    event.preventDefault();
    loadWeatherAdvisory();
});


// ============================================================
// PERSONALIZED CROP DISEASE EARLY WARNING
// ============================================================
async function loadEarlyWarning() {
    const status = communityNode("earlyWarningStatus");
    if (!status) return;
    const location = communityNode("earlyWarningLocation")?.value.trim() || "";
    const crop = communityNode("earlyWarningCrop")?.value || "General";
    if (!location) {
        status.textContent = "Enter your district or nearest town to check early-warning signals.";
        return;
    }
    status.textContent = "Checking weather conditions and your recent PlantAI scan history...";
    communityNode("earlyWarningResult").innerHTML = "";
    communityNode("earlyWarningHistory").innerHTML = '<p class="community-empty">Loading your recent scan history...</p>';
    communityNode("earlyWarningWeather").innerHTML = '<p class="community-empty">Loading local forecast...</p>';
    try {
        const params = new URLSearchParams({ location, crop });
        const response = await authenticatedFetch("/community/early-warning?" + params.toString());
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not generate early-warning information.");
        const level = data.alert_level || "normal";
        const label = level === "watch" ? "Weather watch" : level === "monitor" ? "Monitor conditions" : "Routine scouting";
        const icon = level === "watch" ? "⚠️" : level === "monitor" ? "👀" : "✓";
        const place = [data.location?.name, data.location?.admin1].filter(Boolean).join(", ");
        communityNode("earlyWarningResult").innerHTML = `
            <article class="early-warning-status-card ${level}">
                <div class="early-warning-status-top"><span>${icon} ${communityEscapeHtml(label)}</span><small>${communityEscapeHtml(place)}</small></div>
                <h3>${communityEscapeHtml(data.headline || "Field monitoring guidance")}</h3>
                <p>${communityEscapeHtml(data.action || "")}</p>
                <small>Selected crop: ${communityEscapeHtml(data.crop || crop)} · Based on current forecast and your recent scan history.</small>
            </article>`;
        const diagnoses = data.frequent_diagnoses || [];
        communityNode("earlyWarningHistory").innerHTML = `
            <p class="early-warning-history-note">${communityEscapeHtml(data.personal_history_note || "")}</p>
            <p class="early-warning-history-count">Recent confident scans considered: <strong>${Number(data.recent_diagnosis_count || 0)}</strong></p>
            ${diagnoses.length ? '<ul class="early-warning-disease-list">' + diagnoses.map(item => '<li><span>' + communityEscapeHtml(item.disease_name) + '</span><strong>' + Number(item.count) + '</strong></li>').join("") + '</ul>' : '<p class="community-empty">No recurring disease labels in your recent confident scans.</p>'}`;
        const days = data.daily_forecast || [];
        communityNode("earlyWarningWeather").innerHTML = `
            <div class="early-warning-weather-summary"><span>Humidity now</span><strong>${data.current_weather?.humidity_percent == null ? "—" : Number(data.current_weather.humidity_percent) + "%"}</strong></div>
            <div class="early-warning-weather-summary"><span>Rain alert</span><strong>${data.rain_alert ? "Yes" : "No"}</strong></div>
            <div class="early-warning-weather-summary"><span>Heat alert</span><strong>${data.heat_alert ? "Yes" : "No"}</strong></div>
            ${days.slice(0, 5).map(day => '<div class="early-warning-day"><span>' + communityEscapeHtml(day.date) + '</span><span>' + communityEscapeHtml(day.condition || "—") + '</span><strong>' + (day.rain_probability == null ? "—" : Number(day.rain_probability) + "% rain") + '</strong></div>').join("")}`;
        status.textContent = "Early-warning information loaded for " + (place || location) + ".";
    } catch (error) {
        status.textContent = error.message;
        communityNode("earlyWarningResult").innerHTML = '<p class="community-error">' + communityEscapeHtml(error.message) + '</p>';
        communityNode("earlyWarningHistory").innerHTML = '<p class="community-empty">No early-warning data available.</p>';
        communityNode("earlyWarningWeather").innerHTML = '<p class="community-empty">Forecast unavailable. Try again later.</p>';
    }
}

communityNode("earlyWarningForm")?.addEventListener("submit", event => {
    event.preventDefault();
    loadEarlyWarning();
});


// ============================================================
// CROP TREATMENT & RECOVERY GUIDE
// ============================================================
let treatmentCatalogLoaded = false;

async function loadTreatmentCatalog() {
    const status = communityNode("treatmentGuideStatus");
    if (!status || treatmentCatalogLoaded) return;
    status.textContent = "Loading PlantAI diagnosis classes...";
    try {
        const response = await authenticatedFetch("/community/treatment-catalog");
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load diagnosis classes.");
        communityNode("treatmentClassOptions").innerHTML = (data.classes || []).map(name => '<option value="' + communityEscapeHtml(name) + '"></option>').join("");
        treatmentCatalogLoaded = true;
        status.textContent = "Loaded " + (data.classes || []).length + " diagnosis classes. Select the exact class from your scan result.";
    } catch (error) {
        status.textContent = error.message;
    }
}

function treatmentList(title, items, icon) {
    if (!items || !items.length) return "";
    return `<section class="treatment-guide-section"><h3>${icon} ${title}</h3><ul>${items.map(item => '<li>' + communityEscapeHtml(item) + '</li>').join("")}</ul></section>`;
}

async function loadTreatmentGuidance(modelClass) {
    const status = communityNode("treatmentGuideStatus");
    const result = communityNode("treatmentGuideResult");
    status.textContent = "Loading crop care guidance...";
    result.innerHTML = '<p class="community-empty">Loading guidance...</p>';
    try {
        const params = new URLSearchParams({ model_class: modelClass });
        const response = await authenticatedFetch("/community/treatment-guidance?" + params.toString());
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "No guidance found for this diagnosis class.");
        result.innerHTML = `
            <article class="treatment-guide-summary">
                <div><span class="treatment-guide-tag">${communityEscapeHtml(data.status || "Needs review")}</span><h2>${communityEscapeHtml(data.disease_name)}</h2><p>${communityEscapeHtml(data.plant_name)} · Severity: ${communityEscapeHtml(data.severity || "Undetermined")}</p></div>
                <div class="treatment-guide-leaf">🌿</div>
                <p class="treatment-guide-description">${communityEscapeHtml(data.description || "")}</p>
                <small>Model class: ${communityEscapeHtml(data.model_class)}</small>
            </article>
            <div class="treatment-guide-grid">
                ${treatmentList("What may cause it", data.causes, "🔎")}
                ${treatmentList("Symptoms to check", data.symptoms, "🍃")}
                ${treatmentList("Organic and field-care steps", data.organic_treatment, "🌱")}
                ${treatmentList("Chemical treatment considerations", data.chemical_treatment, "🧪")}
                ${treatmentList("Fertilizer guidance", data.fertilizers, "🌾")}
                ${treatmentList("Pest-control considerations", data.pesticides, "🛡️")}
                ${treatmentList("Prevention", data.prevention, "✓")}
            </div>
            <div class="treatment-guide-safety"><strong>⚠️ Safety first</strong><p>${communityEscapeHtml(data.safety_notice || "")}</p></div>
            <p class="treatment-guide-note">${communityEscapeHtml(data.guidance_note || "")}</p>`;
        status.textContent = "Guidance loaded for " + data.plant_name + ".";
    } catch (error) {
        status.textContent = error.message;
        result.innerHTML = '<p class="community-error">' + communityEscapeHtml(error.message) + '</p>';
    }
}

communityNode("treatmentGuideForm")?.addEventListener("submit", event => {
    event.preventDefault();
    const selected = communityNode("treatmentClassSearch").value.trim();
    if (!selected) {
        communityNode("treatmentGuideStatus").textContent = "Choose a diagnosis class first.";
        return;
    }
    loadTreatmentGuidance(selected);
});
