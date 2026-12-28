(() => {
  const roots = document.querySelectorAll('[data-live-chat]');
  if (!roots.length) return;

  function messageElement(message, currentUserId) {
    const article = document.createElement('div');
    article.className = 'chat-message';
    article.dataset.messageId = message.id;
    if (String(message.sender_id) === String(currentUserId)) {
      article.classList.add('chat-message-own');
    }

    const header = document.createElement('div');
    header.className = 'd-flex align-items-center gap-2 mb-1';
    const avatar = document.createElement('span');
    avatar.className = 'hub-avatar';
    avatar.textContent = (message.sender.charAt(0) || '?').toUpperCase();
    const details = document.createElement('div');
    const name = document.createElement('strong');
    name.textContent = message.sender;
    const meta = document.createElement('div');
    meta.className = 'hub-meta';
    meta.textContent = new Date(message.created_at).toLocaleString('de-DE', {
      dateStyle: 'short',
      timeStyle: 'short',
    });
    details.append(name, meta);
    header.append(avatar, details);

    const body = document.createElement('div');
    body.className = 'chat-message-body';
    body.style.whiteSpace = 'pre-line';
    body.textContent = message.body;
    article.append(header, body);
    return article;
  }

  async function poll(root) {
    const list = root.querySelector('[data-message-list]');
    if (!list || !root.dataset.messagesUrl) return;

    const ids = Array.from(
      list.querySelectorAll('[data-message-id]'),
      element => Number(element.dataset.messageId)
    );
    const lastId = ids.reduce((latest, id) => Math.max(latest, id), 0);
    const url = new URL(root.dataset.messagesUrl, window.location.origin);
    url.searchParams.set('since_id', lastId);

    try {
      const response = await fetch(url, {
        headers: { Accept: 'application/json' },
        credentials: 'same-origin',
      });
      if (!response.ok) return;
      const data = await response.json();
      const empty = list.querySelector('.hub-empty');
      if (empty && data.messages.length) empty.remove();

      data.messages.forEach(message => {
        if (message.id <= lastId) return;
        list.appendChild(messageElement(message, root.dataset.currentUserId));
        lastId = message.id;
      });
      if (data.messages.length) list.scrollTop = list.scrollHeight;
    } catch (error) {
      return;
    }
  }

  roots.forEach(root => {
    const schedule = () => {
      window.setTimeout(async () => {
        await poll(root);
        schedule();
      }, 3000);
    };
    schedule();
  });
})();
