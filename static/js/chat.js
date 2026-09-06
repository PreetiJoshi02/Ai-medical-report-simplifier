/**
 * MediLens AI - Interactive Report Chatbot Script
 */

document.addEventListener('DOMContentLoaded', () => {
  const chatForm = document.getElementById('reportChatForm');
  const chatInput = document.getElementById('chatUserInput');
  const chatMessages = document.getElementById('chatMessagesContainer');
  const sendBtn = document.getElementById('sendChatBtn');
  const clearChatBtn = document.getElementById('clearChatBtn');
  const promptChips = document.querySelectorAll('.chat-quick-chip');
  const reportIdEl = document.getElementById('chatReportId');

  const reportId = reportIdEl ? reportIdEl.value : '';
  let conversationHistory = [];

  if (chatForm && chatInput && chatMessages) {
    chatForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const question = chatInput.value.trim();
      if (!question) return;

      await handleSendMessage(question);
    });

    // Quick Prompt Chips
    promptChips.forEach(chip => {
      chip.addEventListener('click', async () => {
        const query = chip.dataset.prompt || chip.textContent.trim();
        if (query) {
          await handleSendMessage(query);
        }
      });
    });

    // Clear Chat
    if (clearChatBtn) {
      clearChatBtn.addEventListener('click', () => {
        chatMessages.innerHTML = `
          <div class="chat-bubble ai animate-fade-in">
            <div class="d-flex align-items-center gap-2 mb-1 text-primary fw-bold">
              <i class="bi bi-robot"></i> MediLens Assistant
            </div>
            Hello! I'm here to help explain your medical report in simple terms. Ask me about any specific test, what reference ranges mean, or suggestions on what to ask your doctor.
          </div>
        `;
        conversationHistory = [];
      });
    }
  }

  async function handleSendMessage(question) {
    if (!chatInput || !sendBtn) return;

    chatInput.value = '';
    chatInput.disabled = true;
    sendBtn.disabled = true;

    // 1. Append User Message
    appendMessage(question, 'user');

    // 2. Append Loading / Typing indicator
    const typingId = 'typingIndicator_' + Date.now();
    appendTypingIndicator(typingId);

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          report_id: reportId,
          question: question,
          history: conversationHistory
        })
      });

      const result = await response.json();
      removeTypingIndicator(typingId);

      if (!response.ok || !result.success) {
        throw new Error(result.error || 'Failed to get answer from MediLens Assistant.');
      }

      // Record to history
      conversationHistory.push({ role: 'user', content: question });
      conversationHistory.push({ role: 'assistant', content: result.answer });

      // 3. Append AI Response
      appendMessage(result.answer, 'ai');

    } catch (err) {
      removeTypingIndicator(typingId);
      appendMessage(`⚠️ ${err.message || 'Could not connect to the assistant. Please try again.'}`, 'ai');
    } finally {
      chatInput.disabled = false;
      sendBtn.disabled = false;
      chatInput.focus();
    }
  }

  function appendMessage(text, sender) {
    const bubble = document.createElement('div');
    bubble.className = `chat-bubble ${sender} animate-fade-in`;

    if (sender === 'ai') {
      const header = document.createElement('div');
      header.className = 'd-flex align-items-center gap-2 mb-1 text-primary fw-bold';
      header.innerHTML = '<i class="bi bi-robot"></i> MediLens Assistant';
      bubble.appendChild(header);

      const content = document.createElement('div');
      content.innerHTML = formatMarkdown(text);
      bubble.appendChild(content);
    } else {
      bubble.textContent = text;
    }

    chatMessages.appendChild(bubble);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function appendTypingIndicator(id) {
    const typingEl = document.createElement('div');
    typingEl.id = id;
    typingEl.className = 'chat-bubble ai animate-fade-in text-muted';
    typingEl.innerHTML = `
      <div class="d-flex align-items-center gap-2">
        <div class="spinner-grow spinner-grow-sm text-primary" role="status"></div>
        <span>MediLens is reviewing your report...</span>
      </div>
    `;
    chatMessages.appendChild(typingEl);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
  }

  function formatMarkdown(text) {
    if (!text) return '';
    let html = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    // Bold **text**
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    // Italics *text*
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
    // Bullet points
    html = html.replace(/^[•\-\*]\s*(.+)$/gm, '<li>$1</li>');
    if (html.includes('<li>')) {
      html = html.replace(/((?:<li>.*<\/li>\s*)+)/g, '<ul class="mb-2 ps-3">$1</ul>');
    }
    // Newlines
    html = html.replace(/\n\n/g, '<br><br>').replace(/\n/g, '<br>');
    return html;
  }
});
