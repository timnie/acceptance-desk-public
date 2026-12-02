"""Properties of the local Python document pipelines. Run with pytest and Hypothesis."""
from copy import deepcopy
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZipFile

from hypothesis import given, settings, strategies as st

from acceptance_desk import audit
from acceptance_desk.export import merge_decisions
from acceptance_desk.text import normalize
from review_ui.state import read_upload, set_decision
from workbench.session import Session


ALPHABET = tuple('甲乙丙东区酒店稿件🦀𠮷é') + ('\u0301',)
TOKENS = st.text(alphabet=ALPHABET, min_size=1, max_size=8)
BREAKS = st.sampled_from(['\n\n', '\n \n', '\r\n\r\n', '\r\r', '\n\t\n\n'])
DRAWINGS = '<w:r><w:pict><v:shape><v:textbox><w:txbxContent>{}</w:txbxContent></v:textbox></v:shape></w:pict></w:r>'


@settings(max_examples=300, derandomize=True, deadline=None, database=None)
@given(TOKENS, BREAKS, st.booleans(), st.sampled_from(["", "\n    ", "\r\n\t"]))
def test_omitted_first_sentence_keeps_the_remaining_paragraph(token, paragraph_break, reverse, line_gap):
    opening = '第一段保留原样。'
    kept = f'研究覆盖两所高校，编号{token}。'
    edited = kept.replace('两所', '三所')
    a = opening + paragraph_break + '删除这个开场。' + line_gap + kept
    b = opening + paragraph_break + edited
    original, revised = (b, a) if reverse else (a, b)
    result = audit(original, revised, mode='rules_only')
    one_sided, adjacent = result['changes']
    assert (one_sided['alignment'], adjacent['alignment']) == (
        ('0-1', '1-1') if reverse else ('1-0', '1-1')
    )
    set_decision(result, one_sided['id'], 'rejected' if reverse else 'accepted')
    set_decision(result, adjacent['id'], 'accepted' if reverse else 'rejected')
    merged = merge_decisions(result, original, revised)
    indentation = normalize(line_gap).rpartition("\n")[2]
    assert merged.text == normalize(opening + paragraph_break + indentation + kept)
    start, end = merged.change_spans[adjacent['id']]
    assert merged.text[start:end] == kept


def run(text):
    return f'<w:r><w:t>{escape(text)}</w:t></w:r>'


@settings(max_examples=300, derandomize=True, deadline=None, database=None)
@given(st.lists(TOKENS, min_size=1, max_size=5), st.lists(TOKENS, min_size=1, max_size=3))
def test_each_textbox_paragraph_is_emitted_once(chain, siblings):
    nested = ''
    originals = []
    for depth, token in reversed(list(enumerate(chain))):
        prefix, suffix = f'开始{depth}{token}', f'结束{depth}'
        nested = f'<w:p>{run(prefix)}{DRAWINGS.format(nested) if nested else ""}{run(suffix)}</w:p>'
        originals.insert(0, prefix + suffix)
    for token in siblings:
        nested += f'<w:p>{run(token)}</w:p>'
    package = BytesIO()
    xml = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:v="urn:schemas-microsoft-com:vml">'
    with ZipFile(package, 'w') as archive:
        archive.writestr('word/document.xml', f'{xml}<w:body>{nested}</w:body></w:document>')
    assert read_upload(package.getvalue(), 'test.docx') == ('\n\n'.join(originals + siblings), 'txt')


@settings(max_examples=400, derandomize=True, deadline=None, database=None)
@given(TOKENS, BREAKS, st.sampled_from(['accepted', 'rejected']))
def test_roundtrip_and_undo_redo(token, paragraph_break, choice):
    original = f'记录编号{token}。{paragraph_break}问卷共十八份。'
    revised = f'记录编号{token}。{paragraph_break}问卷共十九份。'
    report = audit(original, revised, mode='rules_only')
    session = Session()
    session.load(original, revised, report, title='性质测试', names={}, formats={})
    before = deepcopy(session.review)
    session.record(session.order, '裁决')
    for edit in session.order:
        set_decision(session.review, edit, choice)
    after = deepcopy(session.review)
    assert merge_decisions(after, original, revised).text == normalize(
        revised if choice == 'accepted' else original
    )
    assert session.travel('undo') and session.review == before
    assert session.travel('undo') is None and session.review == before
    assert session.travel('redo') and session.review == after
    assert session.travel('redo') is None and session.review == after
