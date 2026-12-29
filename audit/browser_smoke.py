"""Release-only browser acceptance. Requires Playwright and system Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
import os
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':860})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765')
    page.get_by_text('£798,988.52',exact=True).first.wait_for()
    titles=['Overview','Instrument inspector','Curve explorer','Scenario laboratory','Portfolio comparison','Validation']
    for t in titles:
        page.get_by_role('button',name=t,exact=True).click()
        page.get_by_role('heading',name=t,exact=True).wait_for()
    page.get_by_role('button',name='Scenario laboratory').click()
    page.locator('#inputs summary').click()
    page.locator('#scenario').select_option('parallel');page.locator('#bp').fill('0')
    page.get_by_role('button',name='Apply inputs').click()
    page.get_by_text('Frozen-date curve shock · parallel',exact=False).wait_for()
    assert page.get_by_text('£0.00',exact=True).count()>=3
    page.locator('#scenario').select_option('custom');page.locator('#pairs').fill('[[0.5,-5],[40,5]]')
    page.get_by_role('button',name='Apply inputs').click()
    page.get_by_text('Frozen-date curve shock · custom',exact=False).wait_for()
    page.locator('#csv').fill('broken')
    page.get_by_role('button',name='Apply inputs').click()
    page.get_by_role('alert').get_by_text('Expected',exact=False).wait_for()
    page.get_by_role('button',name='Validation',exact=True).click()
    page.get_by_text('No active valuation.',exact=False).wait_for()
    page.get_by_role('button',name='Portfolio comparison',exact=True).click()
    page.get_by_text('Pinned study',exact=False).wait_for()
    page.get_by_role('button',name='Scenario laboratory',exact=True).click()
    page.locator('#file').set_input_files(str(root/'data/intermediate.csv'))
    page.get_by_role('button',name='Apply inputs').click()
    page.get_by_text('Frozen-date curve shock · custom',exact=False).wait_for()
    with page.expect_download() as download:page.locator('#export').click()
    assert 'Intermediate,GB00BM8Z2T38' in download.value.path().read_text()
    page.set_viewport_size({'width':390,'height':844})
    page.get_by_role('button',name='Overview',exact=True).click()
    assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
    page.locator('#file').set_input_files(str(root/'data/barbell.csv'))
    page.locator('#settle').fill('2025-06-09')
    page.get_by_role('button',name='Apply inputs').click()
    page.get_by_text('Coverage 1/2.',exact=False).wait_for()
    assert 'NaN' not in page.locator('#page').inner_text()
    assert not errors,errors
    print('Passed six view switches, zero shock, custom shock, malformed input, local CSV import/export, 390px overflow and no browser exceptions.',browser.version)
    browser.close()
