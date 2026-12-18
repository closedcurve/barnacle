"""The chat panel: ChatGPT in an embedded browser, plus Push.

Sign in once; the login is kept in ~/Library/Application Support/ConsoleLite/web.
push(text) puts text into the chat's message box (send=True also presses Send).
The site is the store key "chat_url" (Settings > Chat; ChatGPT by default).
push() looks for the usual message box (a contenteditable div or a textarea),
so ChatGPT, Claude, Gemini and most other chat sites work.
"""

import json

from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

from store import DATA_DIR

DEFAULT_URL = "https://chatgpt.com/"

# A normal desktop Chrome identity: some sign-in pages refuse "embedded" browsers.
USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36")

PUSH_JS = r"""
(function(text, send){
  var el = document.querySelector('#prompt-textarea')
        || document.querySelector('div[contenteditable="true"]')
        || document.querySelector('textarea');
  if (!el) { return 'no-composer'; }
  var had = (el.tagName === 'TEXTAREA' ? el.value : (el.innerText || ''));
  if (had.trim().length && !/\s$/.test(had)) { text = '\n\n' + text; }  // a new piece = a new paragraph
  el.focus();
  if (el.tagName === 'TEXTAREA') {
    var set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
    set.call(el, el.value + text);
    el.dispatchEvent(new Event('input', {bubbles: true}));
  } else {
    var sel = window.getSelection();
    sel.selectAllChildren(el);
    sel.collapseToEnd();
    document.execCommand('insertText', false, text);
  }
  if (send) {
    setTimeout(function(){
      var b = document.querySelector('[data-testid="send-button"]')
           || document.querySelector('button[aria-label*="Send"]')
           || document.querySelector('button[aria-label*="send"]');
      if (b && !b.disabled) { b.click(); }
    }, 400);
  }
  return 'ok';
})(%s, %s)
"""


class ChatPanel(QWebEngineView):
    def __init__(self, store=None, parent=None):
        super().__init__(parent)
        self.store = store
        web = DATA_DIR / "web"
        web.mkdir(parents=True, exist_ok=True)
        # Parented to the APP, not this view: the page (child of this view) must
        # be gone before its profile, or Qt warns at quit.
        self.profile = QWebEngineProfile("consolelite", QApplication.instance())
        self.profile.setPersistentStoragePath(str(web))
        self.profile.setCachePath(str(web / "cache"))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        self.profile.setHttpUserAgent(USER_AGENT)
        self.setPage(QWebEnginePage(self.profile, self))
        self.home()

    def home(self):
        url = self.store.get("chat_url", DEFAULT_URL) if self.store is not None else DEFAULT_URL
        self.setUrl(QUrl(url))

    def push(self, text, send=False, done=None):
        """Put text into the chat's message box. done(result) gets 'ok' or 'no-composer'."""
        if not text:
            return
        js = PUSH_JS % (json.dumps(text), "true" if send else "false")
        self.page().runJavaScript(js, 0, done or (lambda _r: None))
