document.addEventListener('DOMContentLoaded', () => {
  const sidebar = document.getElementById('sidebar');
  const toggle = document.getElementById('sidebarToggle');
  const collapseBtn = document.getElementById('sidebarCollapseBtn');
  const backdrop = document.getElementById('sidebarBackdrop');

  const setCollapsed = (collapsed) => {
    if (!sidebar) return;
    sidebar.classList.toggle('collapsed', collapsed);
    if (collapseBtn) {
      collapseBtn.classList.toggle('collapsed', collapsed);
      collapseBtn.setAttribute('aria-label', collapsed ? 'Expand sidebar' : 'Collapse sidebar');
      collapseBtn.title = collapsed ? 'Expand sidebar' : 'Collapse sidebar';
    }
    try {
      sessionStorage.setItem('noteflow-sidebar-collapsed', collapsed ? '1' : '0');
    } catch (error) {
      void error;
    }
  };

  try {
    if (sidebar && sessionStorage.getItem('noteflow-sidebar-collapsed') === '1') {
      setCollapsed(true);
    }
  } catch (error) {
    void error;
  }

  if (collapseBtn && sidebar) {
    collapseBtn.addEventListener('click', () => {
      setCollapsed(!sidebar.classList.contains('collapsed'));
    });
  }

  if (toggle && sidebar && backdrop) {
    toggle.addEventListener('click', () => {
      sidebar.classList.toggle('open');
      backdrop.classList.toggle('show');
    });
    backdrop.addEventListener('click', () => {
      sidebar.classList.remove('open');
      backdrop.classList.remove('show');
    });
  }

  document.querySelectorAll('[data-toggle="cat"]').forEach(btn => {
    btn.addEventListener('click', () => {
      const item = btn.closest('.cat-item');
      if (!item) return;
      const isOpen = item.classList.contains('open');
      document.querySelectorAll('.cat-item').forEach(other => {
        if (other !== item) {
          other.classList.remove('open', 'active');
        }
      });
      item.classList.toggle('open', !isOpen);
      item.classList.toggle('active', !isOpen);
    });
  });

  document.querySelectorAll('.countup').forEach(el => {
    const target = Number(el.dataset.count || '0');
    let value = 0;
    const step = Math.max(1, Math.floor(target / 32));
    const tick = () => {
      value += step;
      if (value >= target) {
        el.textContent = target;
        return;
      }
      el.textContent = value;
      requestAnimationFrame(tick);
    };
    tick();
  });

  const coverInput = document.getElementById('id_cover_image');
  const coverPreview = document.getElementById('coverPreview');
  const removeCoverBtn = document.getElementById('removeCoverBtn');
  if (coverInput && coverPreview) {
    coverInput.addEventListener('change', () => {
      const file = coverInput.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = e => { coverPreview.src = e.target.result; };
      reader.readAsDataURL(file);
    });
  }
  if (removeCoverBtn && coverInput && coverPreview) {
    removeCoverBtn.addEventListener('click', () => {
      coverInput.value = '';
      coverPreview.removeAttribute('src');
    });
  }

  const ctfSection = document.getElementById('ctfSection');
  const catSelect = document.getElementById('id_category');
  if (ctfSection && catSelect) {
    const syncCtfVisibility = () => {
      const option = catSelect.options[catSelect.selectedIndex];
      ctfSection.style.display = option && option.dataset.slug === 'labs-solving' ? 'block' : 'none';
    };
    catSelect.addEventListener('change', syncCtfVisibility);
    syncCtfVisibility();
  }

  const mainCategory = document.getElementById('id_main_category');
  if (mainCategory && catSelect) {
    const filterSubcats = () => {
      const parent = mainCategory.value;
      Array.from(catSelect.options).forEach(opt => {
        if (!opt.value) return;
        const show = !parent || opt.dataset.parent === parent;
        opt.hidden = !show;
      });
      if (catSelect.selectedOptions.length && catSelect.selectedOptions[0].hidden) {
        catSelect.value = '';
      }
    };
    mainCategory.addEventListener('change', filterSubcats);
    filterSubcats();
  }

  const addShotBtn = document.getElementById('addScreenshotBtn');
  const shotsContainer = document.getElementById('screenshotsContainer');
  if (addShotBtn && shotsContainer) {
    addShotBtn.addEventListener('click', () => {
      const card = document.createElement('div');
      card.className = 'form-section';
      card.innerHTML = '<input type="file" name="screenshot_images" accept="image/*" required><input type="text" name="screenshot_captions" placeholder="Caption"><button type="button" class="btn btn-outline">🗑️</button>';
      card.querySelector('button').addEventListener('click', () => card.remove());
      shotsContainer.appendChild(card);
      card.animate([{transform: 'translateX(15px)', opacity: 0}, {transform: 'translateX(0)', opacity: 1}], {duration: 200});
    });
  }

  const addDocBtn = document.getElementById('addDocBtn');
  const docsContainer = document.getElementById('documentsContainer');
  const docWarning = document.getElementById('docWarning');
  if (addDocBtn && docsContainer) {
    addDocBtn.addEventListener('click', () => {
      const count = docsContainer.querySelectorAll('.doc-item').length;
      if (count >= 10) {
        addDocBtn.style.display = 'none';
        if (docWarning) docWarning.textContent = 'Maximum 10 documents reached.';
        return;
      }
      const row = document.createElement('div');
      row.className = 'doc-item form-section';
      row.innerHTML = '<input type="file" name="document_files" accept=".pdf,.doc,.docx,.txt" required><input type="text" name="document_captions" placeholder="Caption"><button type="button" class="btn btn-outline">🗑️</button>';
      row.querySelector('button').addEventListener('click', () => {
        row.remove();
        addDocBtn.style.display = 'inline-flex';
        if (docWarning) docWarning.textContent = '';
      });
      docsContainer.appendChild(row);
    });
  }

  const protectedToggle = document.getElementById('id_is_protected');
  const pinWrap = document.getElementById('pinFieldWrap');
  if (protectedToggle && pinWrap) {
    const syncPin = () => { pinWrap.style.display = protectedToggle.checked ? 'block' : 'none'; };
    protectedToggle.addEventListener('change', syncPin);
    syncPin();
  }

  const scheduleToggle = document.getElementById('scheduleToggle');
  const scheduleWrap = document.getElementById('scheduleWrap');
  if (scheduleToggle && scheduleWrap) {
    const syncSchedule = () => { scheduleWrap.style.display = scheduleToggle.checked ? 'block' : 'none'; };
    scheduleToggle.addEventListener('change', syncSchedule);
    syncSchedule();
  }

  const progressBar = document.getElementById('progressBar');
  if (progressBar) {
    document.addEventListener('scroll', () => {
      const scrollTop = document.documentElement.scrollTop || document.body.scrollTop;
      const scrollHeight = (document.documentElement.scrollHeight - document.documentElement.clientHeight);
      const progress = scrollHeight > 0 ? (scrollTop / scrollHeight) * 100 : 0;
      progressBar.style.width = progress + '%';
    });
  }

  const bellButton = document.getElementById('bellButton');
  const bellDropdown = document.getElementById('bellDropdown');
  if (bellButton && bellDropdown) {
    bellButton.addEventListener('click', () => bellDropdown.classList.toggle('open'));
  }

  const markReadBtn = document.getElementById('markReadBtn');
  if (markReadBtn) {
    markReadBtn.addEventListener('click', () => {
      fetch(markReadBtn.dataset.url, {
        method: 'POST',
        headers: {
          'X-CSRFToken': getCookie('csrftoken'),
        },
      }).then(() => window.location.reload());
    });
  }

  const avatarMenuBtn = document.getElementById('avatarMenuBtn');
  const avatarDropdown = document.getElementById('avatarDropdown');
  if (avatarMenuBtn && avatarDropdown) {
    avatarMenuBtn.addEventListener('click', () => avatarDropdown.classList.toggle('open'));
  }

  document.querySelectorAll('.toggle-pass').forEach(btn => {
    btn.addEventListener('click', () => {
      const input = btn.parentElement.querySelector('input');
      if (!input) return;
      input.type = input.type === 'password' ? 'text' : 'password';
    });
  });

  const pw = document.getElementById('id_password1');
  const pw2 = document.getElementById('id_password2');
  const strengthBar = document.getElementById('strengthBar');
  const pwMatchHint = document.getElementById('pwMatchHint');
  if (pw && strengthBar) {
    pw.addEventListener('input', () => {
      const value = pw.value;
      let score = 0;
      if (value.length >= 8) score++;
      if (/[A-Z]/.test(value) && /\d/.test(value)) score++;
      if (/[^\w]/.test(value)) score++;
      const widths = ['20%', '50%', '100%'];
      const colors = ['#ef4444', '#f97316', '#22c55e'];
      strengthBar.style.width = widths[Math.max(0, score - 1)] || '0';
      strengthBar.style.background = colors[Math.max(0, score - 1)] || '#ddd';
    });
  }
  if (pw && pw2 && pwMatchHint) {
    const syncMatch = () => {
      pwMatchHint.textContent = pw2.value && pw.value !== pw2.value ? 'Passwords do not match' : 'Passwords must match';
      pwMatchHint.style.color = pw2.value && pw.value !== pw2.value ? '#ef4444' : '#6b7280';
    };
    pw2.addEventListener('input', syncMatch);
    pw.addEventListener('input', syncMatch);
  }

  const bio = document.getElementById('id_bio');
  const bioCounter = document.getElementById('bioCounter');
  if (bio && bioCounter) {
    const syncBio = () => { bioCounter.textContent = bio.value.length; };
    bio.addEventListener('input', syncBio);
    syncBio();
  }
});

function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}
