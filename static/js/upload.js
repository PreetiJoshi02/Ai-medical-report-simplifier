/**
 * MediLens AI - File Upload and Analysis Script
 */

document.addEventListener('DOMContentLoaded', () => {
  const dropzone = document.getElementById('uploadDropzone');
  const fileInput = document.getElementById('reportFileInput');
  const filePreview = document.getElementById('filePreviewCard');
  const fileNameEl = document.getElementById('previewFileName');
  const fileSizeEl = document.getElementById('previewFileSize');
  const fileIconEl = document.getElementById('previewFileIcon');
  const removeFileBtn = document.getElementById('removeFileBtn');
  const analyzeBtn = document.getElementById('analyzeBtn');
  const uploadProgress = document.getElementById('uploadProgressContainer');
  const progressBar = document.getElementById('uploadProgressBar');
  const progressStatus = document.getElementById('progressStatusText');
  const uploadErrorAlert = document.getElementById('uploadErrorAlert');
  const uploadErrorText = document.getElementById('uploadErrorText');

  // Text Tab Elements
  const textInputArea = document.getElementById('rawReportText');
  const analyzeTextBtn = document.getElementById('analyzeTextBtn');

  let selectedFile = null;

  if (dropzone && fileInput) {
    // Click dropzone to open file selector
    dropzone.addEventListener('click', () => fileInput.click());

    // Drag and Drop Events
    ['dragenter', 'dragover'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.add('drag-over');
      });
    });

    ['dragleave', 'drop'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove('drag-over');
      });
    });

    dropzone.addEventListener('drop', (e) => {
      const files = e.dataTransfer.files;
      if (files && files.length > 0) {
        handleFileSelection(files[0]);
      }
    });

    fileInput.addEventListener('change', () => {
      if (fileInput.files && fileInput.files.length > 0) {
        handleFileSelection(fileInput.files[0]);
      }
    });
  }

  function handleFileSelection(file) {
    hideError();
    const allowed = ['pdf', 'png', 'jpg', 'jpeg', 'txt'];
    const ext = file.name.split('.').pop().toLowerCase();

    if (!allowed.includes(ext)) {
      showError(`Unsupported file format (.${ext}). Please select a PDF, PNG, JPG, JPEG, or TXT file.`);
      return;
    }

    if (file.size > 16 * 1024 * 1024) {
      showError(`File size exceeds 16MB limit (${(file.size / (1024 * 1024)).toFixed(1)}MB). Please choose a smaller file.`);
      return;
    }

    if (file.size === 0) {
      showError("The selected file is empty (0 bytes).");
      return;
    }

    selectedFile = file;

    // Update Preview UI
    if (fileNameEl) fileNameEl.textContent = file.name;
    if (fileSizeEl) fileSizeEl.textContent = formatBytes(file.size);
    if (fileIconEl) {
      if (ext === 'pdf') {
        fileIconEl.className = 'bi bi-file-earmark-pdf text-danger fs-2';
      } else if (['png', 'jpg', 'jpeg'].includes(ext)) {
        fileIconEl.className = 'bi bi-file-earmark-image text-primary fs-2';
      } else {
        fileIconEl.className = 'bi bi-file-earmark-text text-secondary fs-2';
      }
    }

    if (dropzone) dropzone.classList.add('d-none');
    if (filePreview) filePreview.classList.remove('d-none');
    if (analyzeBtn) analyzeBtn.disabled = false;
  }

  if (removeFileBtn) {
    removeFileBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      resetFileInput();
    });
  }

  function resetFileInput() {
    selectedFile = null;
    if (fileInput) fileInput.value = '';
    if (filePreview) filePreview.classList.add('d-none');
    if (dropzone) dropzone.classList.remove('d-none');
    if (analyzeBtn) analyzeBtn.disabled = true;
    hideError();
  }

  // File Upload Submission
  if (analyzeBtn) {
    analyzeBtn.addEventListener('click', async () => {
      if (!selectedFile) {
        showError("Please select a medical report file first.");
        return;
      }

      const formData = new FormData();
      formData.append('file', selectedFile);

      await submitReport(formData, '/api/analyze', analyzeBtn);
    });
  }

  // Raw Text Analysis Submission
  if (analyzeTextBtn) {
    analyzeTextBtn.addEventListener('click', async () => {
      const text = textInputArea.value.trim();
      if (!text) {
        showError("Please enter or paste your medical report text.");
        return;
      }

      if (text.length < 10) {
        showError("Medical report text is too short to analyze.");
        return;
      }

      const formData = new FormData();
      formData.append('report_text', text);

      await submitReport(formData, '/api/analyze', analyzeTextBtn);
    });
  }

  async function submitReport(formData, endpoint, buttonEl) {
    hideError();
    buttonEl.disabled = true;
    if (uploadProgress) uploadProgress.classList.remove('d-none');

    // Simulate progressive status
    let progress = 10;
    const progressInterval = setInterval(() => {
      progress += Math.floor(Math.random() * 15) + 5;
      if (progress > 90) progress = 90;
      if (progressBar) progressBar.style.width = `${progress}%`;
      if (progressStatus) {
        if (progress < 40) progressStatus.textContent = 'Extracting and cleaning text from document...';
        else if (progress < 75) progressStatus.textContent = 'Running AI clinical parameter extraction...';
        else progressStatus.textContent = 'Classifying reference ranges & generating plain-language summary...';
      }
    }, 400);

    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        body: formData
      });

      clearInterval(progressInterval);

      const result = await response.json();

      if (!response.ok || !result.success) {
        throw new Error(result.error || 'Failed to process report.');
      }

      if (progressBar) progressBar.style.width = '100%';
      if (progressStatus) progressStatus.textContent = 'Analysis complete! Redirecting to dashboard...';

      setTimeout(() => {
        window.location.href = `/dashboard/${result.report_id}`;
      }, 600);

    } catch (err) {
      clearInterval(progressInterval);
      if (uploadProgress) uploadProgress.classList.add('d-none');
      buttonEl.disabled = false;
      showError(err.message || 'An unexpected error occurred while analyzing the document.');
    }
  }

  function showError(msg) {
    if (uploadErrorText && uploadErrorAlert) {
      uploadErrorText.textContent = msg;
      uploadErrorAlert.classList.remove('d-none');
      uploadErrorAlert.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }

  function hideError() {
    if (uploadErrorAlert) {
      uploadErrorAlert.classList.add('d-none');
    }
  }

  function formatBytes(bytes, decimals = 1) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
  }
});
