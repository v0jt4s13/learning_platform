/* global ContentRenderer */
var ContentRenderer = (function () {
  'use strict';

  // ── low-level helpers ───────────────────────────────────────────────────────

  function esc(s) {
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  // ── fence renderers ─────────────────────────────────────────────────────────

  function renderMarkdown(text) {
    var html = esc(text);
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
    html = html.replace(/^###\s(.+)$/gm, '<h4>$1</h4>');
    html = html.replace(/^##\s(.+)$/gm,  '<h3>$1</h3>');
    html = html.replace(/^#\s(.+)$/gm,   '<h2>$1</h2>');
    // list blocks
    html = html.replace(/(?:^[-*]\s.+$[\n]?)+/gm, function (block) {
      var items = block.trim().split('\n').map(function (l) {
        return '<li>' + l.replace(/^[-*]\s/, '') + '</li>';
      });
      return '<ul>' + items.join('') + '</ul>';
    });
    return '<div class="ce-md-content">' + html + '</div>';
  }

  function renderFence(lang, content) {
    if (lang === 'prompt') {
      return '<div class="ce-prompt-block"><div class="ce-block-label">Prompt</div><pre>' + esc(content) + '</pre></div>';
    }
    if (lang === 'md' || lang === 'markdown') {
      return '<div class="ce-md-block"><div class="ce-block-label">Markdown</div>' + renderMarkdown(content) + '</div>';
    }
    if (lang === 'data') {
      return '<div class="ce-data-block"><div class="ce-block-label">Dane</div><pre>' + esc(content) + '</pre></div>';
    }
    if (lang === 'tree') {
      return '<div class="ce-tree-block"><div class="ce-block-label">Struktura plików</div><pre>' + esc(content) + '</pre></div>';
    }
    var label = lang || 'kod';
    return '<div class="ce-code-block"><div class="ce-lang-label">' + esc(label) + '</div><pre>' + esc(content) + '</pre></div>';
  }

  // ── text buffer → <p> blocks ────────────────────────────────────────────────
  // Consecutive regular lines are accumulated and flushed as <p> elements
  // separated at blank lines.

  function flushBuffer(buf) {
    if (!buf.length) return '';
    var html = '';
    var para = [];
    buf.forEach(function (line) {
      if (line === '') {
        if (para.length) { html += '<p class="ce-text">' + para.join('<br>') + '</p>'; para = []; }
      } else {
        para.push(esc(line));
      }
    });
    if (para.length) html += '<p class="ce-text">' + para.join('<br>') + '</p>';
    return html;
  }

  // ── main render ─────────────────────────────────────────────────────────────

  function render(raw) {
    if (!raw) return '';
    var lines = raw.split('\n');
    var html = '';
    var buf = [];   // regular-text accumulator
    var i = 0;

    while (i < lines.length) {
      var line = lines[i];

      // ── code fence ────────────────────────────────────────────────────────
      var fenceMatch = line.match(/^```(\w*)$/);
      if (fenceMatch) {
        html += flushBuffer(buf); buf = [];
        var lang = (fenceMatch[1] || '').toLowerCase();
        var body = [];
        i++;
        while (i < lines.length && lines[i] !== '```') { body.push(lines[i]); i++; }
        i++; // skip closing ```
        html += renderFence(lang, body.join('\n'));
        continue;
      }

      // ── 💡 info tip ───────────────────────────────────────────────────────
      if (/^💡/.test(line)) {
        html += flushBuffer(buf); buf = [];
        html += '<div class="ce-info-tip">' + esc(line) + '</div>';
        i++; continue;
      }

      // ── ⚠️ warning ────────────────────────────────────────────────────────
      if (/^⚠/.test(line)) {
        html += flushBuffer(buf); buf = [];
        html += '<div class="ce-info-warn">' + esc(line) + '</div>';
        i++; continue;
      }

      // ── Zasoby section ────────────────────────────────────────────────────
      if (line.trim() === 'Zasoby') {
        html += flushBuffer(buf); buf = [];
        var items = [];
        i++;
        while (i < lines.length) {
          var zl = lines[i].trim();
          if (!zl) { i++; break; }
          if (/^Zadanie/.test(zl) || zl === 'Completed') break;
          items.push(zl.replace(/^[-*]\s*/, ''));
          i++;
        }
        if (items.length) {
          html += '<div class="ce-zasoby"><div class="ce-block-label">Zasoby</div><ul>';
          items.forEach(function (item) { html += '<li>' + esc(item) + '</li>'; });
          html += '</ul></div>';
        }
        continue;
      }

      // ── Zadanie: / Zadanie (bonus): ───────────────────────────────────────
      var zadMatch = line.match(/^(Zadanie(?:\s*\([^)]*\))?\s*):/);
      if (zadMatch) {
        html += flushBuffer(buf); buf = [];
        var isBonus = /bonus/i.test(line);
        var colonIdx = line.indexOf(':');
        var zadLabel = line.slice(0, colonIdx + 1).trim();
        var restOfLine = line.slice(colonIdx + 1).trim();
        var bodyArr = restOfLine ? [restOfLine] : [];
        i++;
        while (i < lines.length) {
          var tl = lines[i].trim();
          if (/^Zadanie/.test(tl) || tl === 'Completed') break;
          bodyArr.push(lines[i]);
          i++;
        }
        while (bodyArr.length && !bodyArr[bodyArr.length - 1].trim()) bodyArr.pop();
        var cls = isBonus ? 'ce-zadanie ce-zadanie-bonus' : 'ce-zadanie';
        html += '<div class="' + cls + '">';
        html += '<div class="ce-block-label">' + esc(zadLabel) + '</div>';
        html += '<div class="ce-zadanie-body">' + esc(bodyArr.join('\n')) + '</div>';
        html += '</div>';
        continue;
      }

      // ── Completed ─────────────────────────────────────────────────────────
      if (line.trim() === 'Completed') {
        html += flushBuffer(buf); buf = [];
        html += '<span class="ce-completed">✓ Completed</span>';
        i++; continue;
      }

      // ── regular line → buffer ─────────────────────────────────────────────
      buf.push(line);
      i++;
    }

    html += flushBuffer(buf);
    return html;
  }

  // ── mark toolbar ────────────────────────────────────────────────────────────
  // Wraps the selected text in the textarea with a ``` fence.
  // Uses mousedown + preventDefault so the textarea never loses focus/selection.

  function initMarkToolbar(textareaId, toolbarId) {
    var textarea = document.getElementById(textareaId);
    var toolbar  = document.getElementById(toolbarId);
    if (!textarea || !toolbar) return;

    function updateState() {
      if (textarea.selectionStart !== textarea.selectionEnd) {
        toolbar.classList.remove('ce-toolbar-inactive');
      } else {
        toolbar.classList.add('ce-toolbar-inactive');
      }
    }

    textarea.addEventListener('mouseup',  updateState);
    textarea.addEventListener('keyup',    updateState);
    textarea.addEventListener('select',   updateState);
    textarea.addEventListener('blur',     function () { toolbar.classList.add('ce-toolbar-inactive'); });

    toolbar.querySelectorAll('.ce-mark-btn[data-fence]').forEach(function (btn) {
      btn.addEventListener('mousedown', function (e) { e.preventDefault(); }); // keep textarea focus
      btn.addEventListener('click', function () {
        var start = textarea.selectionStart;
        var end   = textarea.selectionEnd;
        if (start === end) return;
        var text     = textarea.value;
        var selected = text.slice(start, end);
        var fence    = btn.dataset.fence;
        var wrapped  = '```' + fence + '\n' + selected + '\n```';
        textarea.value = text.slice(0, start) + wrapped + text.slice(end);
        textarea.setSelectionRange(start, start + wrapped.length);
        textarea.dispatchEvent(new Event('input'));
        textarea.focus();
      });
    });

    toolbar.classList.add('ce-toolbar-inactive');
  }

  // ── auto-detect ─────────────────────────────────────────────────────────────
  // Scans pasted plain text and inserts ``` fence markers where patterns match.
  // Runs only on the pasted chunk (not the whole textarea), so manual edits
  // made earlier are never re-processed.

  var LANG_LABELS = {
    // shell
    'bash': 'bash', 'sh': 'bash', 'shell': 'bash', 'terminal': 'bash', 'console': 'bash',
    // python
    'python': 'python', 'py': 'python', 'python3': 'python',
    // js / ts
    'javascript': 'javascript', 'js': 'javascript',
    'typescript': 'typescript', 'ts': 'typescript',
    // web
    'html': 'html', 'css': 'css',
    // data
    'sql': 'sql', 'json': 'json',
    // content types
    'md': 'md', 'markdown': 'md',
    'prompt': 'prompt',
    'data': 'data',
    'tree': 'tree',
  };

  // Lines that strongly indicate a shell/bash block (must match from start of trimmed line)
  var SHELL_PREFIXES = [
    'git ', 'npm ', 'npx ', 'yarn ', 'pnpm ',
    'pip ', 'pip3 ', 'pipx ',
    'node ', 'python ', 'python3 ', 'deno ',
    'docker ', 'docker-compose ', 'kubectl ', 'helm ',
    'claude ', 'claude-code ',
    'curl ', 'wget ', 'ssh ', 'scp ', 'rsync ',
    'brew ', 'apt ', 'apt-get ', 'yum ', 'dnf ', 'pacman ',
    'sudo ', 'chmod ', 'chown ', 'mkdir ', 'rm ', 'cp ', 'mv ',
    'export ', 'echo ', 'cat ', 'grep ', 'sed ', 'awk ',
    '$ ', '> ', '% ',
  ];

  function isShellLine(line, extraPrefixes) {
    var t = line.trim();
    for (var k = 0; k < SHELL_PREFIXES.length; k++) {
      if (t.startsWith(SHELL_PREFIXES[k])) return true;
    }
    if (extraPrefixes) {
      for (var j = 0; j < extraPrefixes.length; j++) {
        if (extraPrefixes[j] && t.startsWith(extraPrefixes[j])) return true;
      }
    }
    return false;
  }

  function isTreeLine(line) {
    return /^[├└│]/.test(line.trim());
  }

  function autoDetect(text, extraPrefixes) {
    var lines = text.split('\n');
    var out   = [];
    var i     = 0;

    while (i < lines.length) {
      var line    = lines[i];
      var trimmed = line.trim();

      // ── skip already-fenced blocks ────────────────────────────────────────
      if (/^```/.test(line)) {
        out.push(line); i++;
        while (i < lines.length && lines[i] !== '```') { out.push(lines[i]); i++; }
        if (i < lines.length) { out.push(lines[i]); i++; }
        continue;
      }

      // ── Rule 1: standalone language label ─────────────────────────────────
      // A line that is ONLY a known lang name, followed by non-empty content.
      var label = trimmed.toLowerCase();
      if (LANG_LABELS.hasOwnProperty(label) && i + 1 < lines.length && lines[i + 1].trim() !== '') {
        var lang  = LANG_LABELS[label];
        var block = [];
        i++;
        // collect until blank line or another potential label or end
        while (i < lines.length && lines[i].trim() !== '') {
          block.push(lines[i]);
          i++;
        }
        out.push('```' + lang);
        block.forEach(function (l) { out.push(l); });
        out.push('```');
        continue;
      }

      // ── Rule 2: consecutive shell-command lines ───────────────────────────
      if (isShellLine(line, extraPrefixes)) {
        var shellBlock = [];
        while (i < lines.length) {
          if (isShellLine(lines[i], extraPrefixes)) {
            shellBlock.push(lines[i]); i++;
          } else if (lines[i].trim() === '' && i + 1 < lines.length && isShellLine(lines[i + 1], extraPrefixes)) {
            // allow a single blank line inside a shell block
            shellBlock.push(lines[i]);
            shellBlock.push(lines[i + 1]);
            i += 2;
          } else {
            break;
          }
        }
        // trim trailing blank lines
        while (shellBlock.length && shellBlock[shellBlock.length - 1].trim() === '') shellBlock.pop();
        out.push('```bash');
        shellBlock.forEach(function (l) { out.push(l); });
        out.push('```');
        continue;
      }

      // ── Rule 3: file tree (box-drawing characters) ────────────────────────
      var nextTrimmed = i + 1 < lines.length ? lines[i + 1].trim() : '';
      var isTreeRoot  = trimmed.length > 0 && /\/$/.test(trimmed) && /^[├└│]/.test(nextTrimmed);
      if (isTreeRoot || isTreeLine(line)) {
        var treeBlock = [line];
        i++;
        while (i < lines.length && lines[i].trim() !== '') {
          treeBlock.push(lines[i]);
          i++;
        }
        out.push('```tree');
        treeBlock.forEach(function (l) { out.push(l); });
        out.push('```');
        continue;
      }

      // ── Rule 4: JSON / array literal ─────────────────────────────────────
      if (trimmed.length && (trimmed[0] === '{' || trimmed[0] === '[')) {
        var jsonBlock = [line];
        i++;
        while (i < lines.length && lines[i].trim() !== '') {
          jsonBlock.push(lines[i]);
          i++;
        }
        out.push('```json');
        jsonBlock.forEach(function (l) { out.push(l); });
        out.push('```');
        continue;
      }

      // ── regular line ──────────────────────────────────────────────────────
      out.push(line);
      i++;
    }

    return out.join('\n');
  }

  // Attaches the paste-time auto-detect to a textarea.
  // Fires only on paste so manual edits are never re-scanned.
  function initAutoDetect(textareaId, afterPaste, getExtraPrefixes) {
    var textarea = document.getElementById(textareaId);
    if (!textarea) return;

    textarea.addEventListener('paste', function (e) {
      e.preventDefault();
      var pasted   = (e.clipboardData || window.clipboardData).getData('text');
      var extra    = typeof getExtraPrefixes === 'function' ? getExtraPrefixes() : null;
      var detected = autoDetect(pasted, extra);
      var start    = textarea.selectionStart;
      var end      = textarea.selectionEnd;
      textarea.value = textarea.value.slice(0, start) + detected + textarea.value.slice(end);
      textarea.setSelectionRange(start + detected.length, start + detected.length);
      textarea.dispatchEvent(new Event('input'));
      if (typeof afterPaste === 'function') afterPaste(textarea.value);
    });
  }

  // ── applyRules ──────────────────────────────────────────────────────────────
  // Returns { trimStart, trimEnd, title } based on user-configured rules.
  // trimStart/trimEnd are character offsets into the normalized (LF-only) text,
  // or null if the rule has no effect.
  function applyRules(text, rules) {
    var result = { trimStart: null, trimEnd: null, title: '' };
    if (!rules) return result;

    var normalized = text.replace(/\r\n/g, '\n');
    var lines      = normalized.split('\n');
    var cutFirst   = Math.max(0, parseInt(rules.cut_first_n_lines, 10) || 0);
    var cutLast    = Math.max(0, parseInt(rules.cut_last_n_lines,  10) || 0);
    var titleIdx   = Math.max(0, parseInt(rules.title_from_line,   10) || 0);

    // ignore trailing empty element from a trailing newline when counting lines
    var n = lines.length;
    while (n > 0 && lines[n - 1] === '') n--;

    if (titleIdx > 0 && titleIdx <= n) {
      result.title = lines[titleIdx - 1].trim();
    }

    if (cutFirst > 0 || cutLast > 0) {
      var firstN = Math.min(cutFirst, n);
      var lastN  = Math.min(cutLast,  n);

      var startOff = 0;
      for (var a = 0; a < firstN; a++) startOff += lines[a].length + 1;
      startOff = Math.min(startOff, normalized.length);

      var endOff = normalized.length;
      if (lastN > 0) {
        endOff = 0;
        for (var b = 0; b < n - lastN; b++) endOff += lines[b].length + 1;
        endOff = Math.min(endOff, normalized.length);
      }

      if (startOff < endOff) {
        result.trimStart = startOff;
        result.trimEnd   = endOff;
      }
    }

    return result;
  }

  return { render: render, autoDetect: autoDetect, initMarkToolbar: initMarkToolbar, initAutoDetect: initAutoDetect, applyRules: applyRules };
}());
