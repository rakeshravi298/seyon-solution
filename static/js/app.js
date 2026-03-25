// AdCraft Studio - Frontend Logic

document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const placeholder = document.getElementById('placeholder');
    const previewContainer = document.getElementById('previewContainer');
    const imagePreview = document.getElementById('imagePreview');
    const removeBtn = document.getElementById('removeBtn');
    const generateBtn = document.getElementById('generateBtn');
    const styleBtns = document.querySelectorAll('.style-btn');
    const customPrompt = document.getElementById('customPrompt');
    const aspectRatioSelect = document.getElementById('aspectRatio');
    
    const resultsSection = document.getElementById('resultsSection');
    const resultImage = document.getElementById('resultImage');
    const loadingOverlay = document.getElementById('loadingOverlay');
    const progressBar = document.getElementById('progressBar');
    const downloadBtn = document.getElementById('downloadBtn');
    const regenerateBtn = document.getElementById('regenerateBtn');

    let currentFile = null;
    let uploadedFilename = null;
    let selectedStyle = 'Clean & Minimal';

    // Drag & Drop
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-active');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-active');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-active');
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            handleFileUpload(file);
        }
    });

    fileInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) handleFileUpload(file);
    });

    // Style Selection
    styleBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            styleBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedStyle = btn.dataset.style;
        });
    });

    async function handleFileUpload(file) {
        currentFile = file;
        
        // Preview locally first
        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            placeholder.classList.add('hidden');
            previewContainer.classList.remove('hidden');
            generateBtn.disabled = false;
        };
        reader.readAsDataURL(file);

        // Upload to server
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            if (data.success) {
                uploadedFilename = data.filename;
                console.log('File uploaded:', uploadedFilename);
            } else {
                alert('Upload failed: ' + data.error);
            }
        } catch (error) {
            console.error('Error uploading file:', error);
        }
    }

    removeBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        currentFile = null;
        uploadedFilename = null;
        imagePreview.src = '';
        previewContainer.classList.add('hidden');
        placeholder.classList.remove('hidden');
        generateBtn.disabled = true;
        fileInput.value = '';
    });

    generateBtn.addEventListener('click', async () => {
        if (!uploadedFilename) return;

        resultsSection.classList.remove('hidden');
        loadingOverlay.classList.remove('hidden');
        resultsSection.scrollIntoView({ behavior: 'smooth' });
        
        // Progress bar animation
        let progress = 0;
        const interval = setInterval(() => {
            if (progress < 90) {
                progress += Math.random() * 5;
                progressBar.style.width = Math.min(progress, 90) + '%';
            }
        }, 500);

        try {
            const response = await fetch('/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    filename: uploadedFilename,
                    style: selectedStyle,
                    prompt: customPrompt.value,
                    aspect_ratio: aspectRatioSelect.value
                })
            });

            const data = await response.json();
            
            clearInterval(interval);
            progressBar.style.width = '100%';

            if (data.success) {
                // Wait a tiny bit for the 100% to show
                setTimeout(() => {
                    resultImage.src = data.ad_url + '?t=' + new Date().getTime(); // Prevent cache
                    loadingOverlay.classList.add('hidden');
                    downloadBtn.href = data.ad_url;
                }, 500);
            } else {
                alert('Generation failed: ' + data.error);
                loadingOverlay.classList.add('hidden');
            }
        } catch (error) {
            clearInterval(interval);
            alert('Error generating ad.');
            loadingOverlay.classList.add('hidden');
            console.error(error);
        }
    });

    regenerateBtn.addEventListener('click', () => {
        generateBtn.click();
    });
});
