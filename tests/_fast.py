# Tests skip the 8 second wait before the velvet sign-in slides up (the real timing is tested in e2e_answers.py).
# They also open the inbox, which is closed to customers until the CEO upgrade (owner, 2026-12-18), so its code stays tested.
JS = "window.__FERALINA_FAST = true; window.__FERALINA_INBOX = true;"

def fast(b):
    np, nc = b.new_page, b.new_context
    def new_context(*a, **k):
        c = nc(*a, **k); c.add_init_script(JS); return c
    def new_page(*a, **k):
        pg = np(*a, **k); pg.add_init_script(JS); return pg
    b.new_context, b.new_page = new_context, new_page
    return b
