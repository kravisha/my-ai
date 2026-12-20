from datetime import datetime, timezone

import pytest

from gateway import console, persistence, taskrun


def run():
    r = taskrun.Run('a task', taskrun.Model('model', (taskrun.Field('x', 'value'),)))
    r.ask('x', 'which value?', tried='looked everywhere')
    return r


@pytest.mark.parametrize('by,because', [('jarvis', 'no time'), ('', 'reason'), ('krish', '')])
def test_restore_rejects_invalid_structured_waiver(by, because):
    b = run().to_dict()
    b['needs'][0].update(state='waived', source='x', waived_by=by, waived_because=because)
    with pytest.raises((taskrun.NotFound, taskrun.NotYours)):
        taskrun.restore(b)


def test_legacy_waiver_text_alone_is_refused():
    b = run().to_dict()
    b['needs'][0].update(state='waived', source='krish left it out: reason')
    with pytest.raises(taskrun.NotFound):
        taskrun.restore(b)


def test_structured_waiver_roundtrip():
    r = run()
    r.need('x').waive(by='krish', because='not applicable')
    assert taskrun.restore(r.to_dict()).need('x').source == r.need('x').source


@pytest.mark.parametrize('value', ['bad date', '2026-01-01T12:00:00', None])
def test_invalid_saved_timestamp_is_refused(value):
    b = run().to_dict()
    b['started'] = value
    with pytest.raises(taskrun.NotFound):
        taskrun.restore(b)


def test_second_answer_refused_without_overwrite():
    r = run()
    r.need('x').answered('42', by='krish')
    with pytest.raises(taskrun.NotFound):
        r.need('x').answered('99', by='krish')
    assert r.need('x').value == '42'


def test_distinct_long_goals_have_distinct_stable_keys():
    prefix = 'a long task ' * 10
    assert taskrun._key_for(prefix + 'one') != taskrun._key_for(prefix + 'two')
    assert taskrun._key_for('!!!') != 'run:'
    assert taskrun._key_for(prefix) == taskrun._key_for(prefix)


@pytest.mark.parametrize('reverse', [False, True])
def test_bad_run_does_not_hide_other_questions(monkeypatch, reverse):
    good = run().to_dict()
    bad = run().to_dict()
    bad['started'] = 'invalid'
    rows = [{'name': 'good', 'bundle': good}, {'name': 'bad', 'bundle': bad}]
    if reverse:
        rows.reverse()
    monkeypatch.setattr(persistence, 'current', lambda *a, **k: rows)
    monkeypatch.setattr(persistence, 'decode', lambda row: row['bundle'])
    errors = []
    questions = console.questions(None, errors=errors)
    assert len(questions) == 1 and questions[0]['run'] == 'good'
    assert errors and errors[0]['run'] == 'bad'


def test_claimed_answerer_and_console_entry_are_recorded_separately(monkeypatch):
    r = run()
    r.need('x').question.of = 'shobana'
    monkeypatch.setattr(console, '_saved_run', lambda *a, **k: r)
    writes = []
    monkeypatch.setattr(taskrun, 'save', lambda *a, **k: writes.append(k))
    console.reply(None, r.key, 'x', '42', by='shobana')
    q = taskrun.restore(r.to_dict()).need('x').question
    assert q.answered_by == 'shobana'
    assert q.entered_by == console.OPERATOR
    assert console.OPERATOR in writes[0]['reason']


def test_legacy_explicit_key_is_preserved():
    b = run().to_dict()
    b['key'] = 'run:legacy-name'
    assert taskrun.restore(b).key == b['key']


def test_bad_question_timestamp_is_refused():
    b = run().to_dict()
    b['needs'][0]['question']['at'] = '2026-01-01T12:00:00'
    with pytest.raises(taskrun.NotFound):
        taskrun.restore(b)


def test_cli_reports_refused_run_without_saying_nothing_waiting(monkeypatch, capsys):
    monkeypatch.setattr(console, 'operator_client', lambda: None)
    def questions(client, *, errors):
        errors.append({'run': 'bad', 'reason': 'invalid date'})
        return []
    monkeypatch.setattr(console, 'questions', questions)
    assert console.main(['questions']) == 0
    output = capsys.readouterr()
    assert 'cannot be restored' in output.err
    assert 'Nothing waiting' not in output.out
