const sampleState = {
  raw_input: 'Mon 21/9, push day. Started around 18:30 at the gym. Bench was 20kg bar + 10 each side, 8 reps, then 30 each side for 6 and 5. Felt heavy today. Superset those with cable rows: 12 reps at 35, 12 at 40, then 10 at 40. After that OHP 25kg x 8 x 3. Last set was ugly but completed.',
  session_date: '2026-09-21',
  session_name: 'Push Day',
  session_place: 'gym',
  session_template: '',
  session_notes: 'Started around 18:30 at the gym. Bench and cable rows were supersetted.',
  exercises: [
    {
      verbatim_raw_text: 'Bench was 20kg bar + 10 each side, 8 reps, then 30 each side for 6 and 5. Felt heavy today.',
      exercise_name: 'Bench press',
      notes: '20 kg bar + 10 kg each side for the first set; 30 kg each side for the second and third sets. Total bar weight was not explicitly confirmed.',
      sets: [
        { rep_count: '8', duration_seconds: '', weight_kg: '' },
        { rep_count: '6', duration_seconds: '', weight_kg: '' },
        { rep_count: '5', duration_seconds: '', weight_kg: '' }
      ]
    },
    {
      verbatim_raw_text: 'cable rows: 12 reps at 35, 12 at 40, then 10 at 40.',
      exercise_name: 'Cable row',
      notes: '',
      sets: [
        { rep_count: '12', duration_seconds: '', weight_kg: '35' },
        { rep_count: '12', duration_seconds: '', weight_kg: '40' },
        { rep_count: '10', duration_seconds: '', weight_kg: '40' }
      ]
    },
    {
      verbatim_raw_text: 'OHP 25kg x 8 x 3. Last set was ugly but completed.',
      exercise_name: 'Overhead press',
      notes: 'Last set was ugly but completed.',
      sets: [
        { rep_count: '8', duration_seconds: '', weight_kg: '25' },
        { rep_count: '8', duration_seconds: '', weight_kg: '25' },
        { rep_count: '8', duration_seconds: '', weight_kg: '25' }
      ]
    }
  ]
};

let state = structuredClone(sampleState);
let records = [structuredClone(sampleState)];
let currentRecord = 1;

const $ = (selector) => document.querySelector(selector);
const rawInput = $('#rawInput');
const exercisesList = $('#exercisesList');
const emptyExercises = $('#emptyExercises');

function escapeHtml(value = '') {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function setValue(selector, value) {
  $(selector).value = value ?? '';
}

function inputValue(value) {
  return value === null || value === undefined ? '' : String(value);
}

function stateFromRecord(record) {
  const expected = record.expected || {};
  return {
    raw_input: record.raw_input || '',
    session_date: inputValue(expected.session_date),
    session_name: inputValue(expected.session_name),
    session_place: inputValue(expected.session_place),
    session_template: inputValue(expected.session_template),
    session_notes: inputValue(expected.session_notes),
    exercises: (expected.exercises || []).map((exercise) => ({
      verbatim_raw_text: inputValue(exercise.verbatim_raw_text),
      exercise_name: inputValue(exercise.exercise_name),
      notes: inputValue(exercise.notes),
      sets: (exercise.sets || []).map((set) => ({
        rep_count: inputValue(set.rep_count),
        duration_seconds: inputValue(set.duration_seconds),
        weight_kg: inputValue(set.weight_kg)
      }))
    }))
  };

}

function renderSession() {
  rawInput.value = state.raw_input;
  setValue('#sessionDate', state.session_date);
  setValue('#sessionName', state.session_name);
  setValue('#sessionPlace', state.session_place);
  setValue('#sessionTemplate', state.session_template);
  setValue('#sessionNotes', state.session_notes);
  $('#rawCount').textContent = `${state.raw_input.length} characters`;
  $('#exerciseCount').textContent = state.exercises.length;
  $('#recordNumber').textContent = String(currentRecord).padStart(2, '0');
  $('#recordTotal').textContent = records.length;
  $('#previousRecord').disabled = currentRecord <= 1;
  $('#nextRecord').disabled = currentRecord >= records.length;
}

function renderExercises() {
  exercisesList.innerHTML = state.exercises.map((exercise, exerciseIndex) => `
    <article class="exercise-card">
      <div class="exercise-card-header">
        <div class="exercise-index"><strong>${String(exerciseIndex + 1).padStart(2, '0')}</strong> Exercise</div>
        <button class="remove-button" type="button" data-action="remove-exercise" data-exercise="${exerciseIndex}">Remove</button>
      </div>
      <div class="exercise-body">
        <div class="exercise-top-grid">
          <label class="field">
            <span>Exercise name <em>required</em></span>
            <input type="text" data-field="exercise_name" data-exercise="${exerciseIndex}" value="${escapeHtml(exercise.exercise_name)}" placeholder="e.g. Bench press">
          </label>
          <label class="field">
            <span>Verbatim raw text <em>required</em></span>
            <textarea class="exercise-source" rows="2" data-field="verbatim_raw_text" data-exercise="${exerciseIndex}" placeholder="Exact source excerpt for this exercise">${escapeHtml(exercise.verbatim_raw_text)}</textarea>
          </label>
        </div>
        <div>
          <div class="sets-header"><span>Sets <em>required</em></span><button class="add-set" type="button" data-action="add-set" data-exercise="${exerciseIndex}">+ Add set</button></div>
          ${exercise.sets.map((set, setIndex) => `
            <div class="set-row">
              <span class="set-number">${setIndex + 1}</span>
              <label class="field"><span>Reps</span><input type="number" min="0" step="1" data-field="rep_count" data-exercise="${exerciseIndex}" data-set="${setIndex}" value="${escapeHtml(set.rep_count)}" placeholder="8"></label>
              <label class="field"><span>Duration (sec)</span><input type="number" min="0" step="1" data-field="duration_seconds" data-exercise="${exerciseIndex}" data-set="${setIndex}" value="${escapeHtml(set.duration_seconds)}" placeholder="- "></label>
              <label class="field"><span>Weight (kg)</span><input type="number" min="0" step="0.1" data-field="weight_kg" data-exercise="${exerciseIndex}" data-set="${setIndex}" value="${escapeHtml(set.weight_kg)}" placeholder="25"></label>
              <button class="remove-set" type="button" data-action="remove-set" data-exercise="${exerciseIndex}" data-set="${setIndex}" aria-label="Remove set ${setIndex + 1}">×</button>
            </div>
          `).join('')}
        </div>
        <label class="field">
          <span>Exercise notes</span>
          <textarea rows="2" data-field="notes" data-exercise="${exerciseIndex}" placeholder="One string: cues, loading interpretation, or effort notes">${escapeHtml(exercise.notes)}</textarea>
        </label>
      </div>
    </article>
  `).join('');
  emptyExercises.hidden = state.exercises.length > 0;
}

function render() {
  renderSession();
  renderExercises();
}

function nullableNumber(value, isFloat = false) {
  if (value === '') return null;
  const parsed = isFloat ? Number.parseFloat(value) : Number.parseInt(value, 10);
  return Number.isFinite(parsed) ? parsed : null;
}

function buildOutput() {
  return {
    raw_input: state.raw_input,
    expected: {
      session_date: state.session_date || null,
      session_name: state.session_name,
      session_place: state.session_place || null,
      session_template: state.session_template || null,
      exercises: state.exercises.map((exercise) => ({
        verbatim_raw_text: exercise.verbatim_raw_text,
        exercise_name: exercise.exercise_name,
        sets: exercise.sets.map((set) => ({
          rep_count: nullableNumber(set.rep_count),
          duration_seconds: nullableNumber(set.duration_seconds),
          weight_kg: nullableNumber(set.weight_kg, true)
        })),
        notes: exercise.notes || null
      })),
      session_notes: state.session_notes || null
    }
  };
}

function formatOutput() {
  return JSON.stringify(buildOutput(), null, 2).replace(/null(?=\s*[,}])/g, 'None');
}

function commitCurrentRecord() {
  records[currentRecord - 1] = buildOutput();
}

function showRecord(recordNumber) {
  commitCurrentRecord();
  currentRecord = recordNumber;
  state = stateFromRecord(records[currentRecord - 1]);
  $('#jsonOutput').value = '';
  $('#copyStatus').textContent = '';
  render();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function downloadDataset() {
  commitCurrentRecord();
  const blob = new Blob([JSON.stringify(records, null, 2)], { type: 'application/json' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = 'jlist_gpt.json';
  link.click();
  URL.revokeObjectURL(link.href);
  $('#datasetStatus').textContent = `Saved ${records.length} records as jlist_gpt.json. Replace your original after backing it up.`;
}

function updateField(target) {
  const exerciseIndex = target.dataset.exercise;
  const setIndex = target.dataset.set;
  const field = target.dataset.field;
  if (exerciseIndex !== undefined) {
    const exercise = state.exercises[Number(exerciseIndex)];
    if (setIndex !== undefined) exercise.sets[Number(setIndex)][field] = target.value;
    else exercise[field] = target.value;
  } else {
    state[field] = target.value;
  }
  if (target === rawInput) $('#rawCount').textContent = `${state.raw_input.length} characters`;
}

function clearAll() {
  state = {
    raw_input: '', session_date: '', session_name: '', session_place: '', session_template: '', session_notes: '', exercises: []
  };
  $('#jsonOutput').value = '';
  $('#copyStatus').textContent = '';
  $('#datasetStatus').textContent = `Record ${currentRecord} cleared. Changes will be included when you save the full list.`;
  render();
  rawInput.focus();
}

document.addEventListener('input', (event) => {
  if (event.target.matches('[data-field], #rawInput, #sessionDate, #sessionName, #sessionPlace, #sessionTemplate, #sessionNotes')) {
    if (event.target.id) {
      const fieldMap = { rawInput: 'raw_input', sessionDate: 'session_date', sessionName: 'session_name', sessionPlace: 'session_place', sessionTemplate: 'session_template', sessionNotes: 'session_notes' };
      event.target.dataset.field = fieldMap[event.target.id];
    }
    updateField(event.target);
  }
});

document.addEventListener('click', async (event) => {
  const button = event.target.closest('button');
  if (!button) return;
  const action = button.dataset.action;
  const exerciseIndex = Number(button.dataset.exercise);
  const setIndex = Number(button.dataset.set);
  if (action === 'add-set') state.exercises[exerciseIndex].sets.push({ rep_count: '', duration_seconds: '', weight_kg: '' });
  if (action === 'remove-set') state.exercises[exerciseIndex].sets.splice(setIndex, 1);
  if (action === 'remove-exercise') state.exercises.splice(exerciseIndex, 1);
  if (action === 'add-set' || action === 'remove-set' || action === 'remove-exercise') render();
});

$('#datasetFile').addEventListener('change', async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const loadedRecords = JSON.parse(await file.text());
    if (!Array.isArray(loadedRecords) || loadedRecords.some((record) => !record || typeof record !== 'object')) {
      throw new Error('The file must contain a JSON list of objects.');
    }
    records = loadedRecords;
    currentRecord = 1;
    state = stateFromRecord(records[0] || {});
    $('#datasetStatus').textContent = `Loaded ${records.length} records from ${file.name}.`;
    $('#jsonOutput').value = '';
    $('#copyStatus').textContent = '';
    render();
  } catch (error) {
    $('#datasetStatus').textContent = `Could not load file: ${error.message}`;
  } finally {
    event.target.value = '';
  }
});

$('#previousRecord').addEventListener('click', () => {
  if (currentRecord > 1) showRecord(currentRecord - 1);
});

$('#nextRecord').addEventListener('click', () => {
  if (currentRecord < records.length) showRecord(currentRecord + 1);
});

$('#addExercise').addEventListener('click', () => {
  state.exercises.push({ verbatim_raw_text: '', exercise_name: '', notes: '', sets: [{ rep_count: '', duration_seconds: '', weight_kg: '' }] });
  render();
  const names = document.querySelectorAll('[data-field="exercise_name"]');
  names[names.length - 1]?.focus();
});

$('#clearAll').addEventListener('click', clearAll);
$('#saveDataset').addEventListener('click', downloadDataset);
$('#createJson').addEventListener('click', () => {
  $('#jsonOutput').value = formatOutput();
  $('#copyStatus').textContent = 'JSON created and ready to copy.';
});
$('#copyJson').addEventListener('click', async () => {
  const output = $('#jsonOutput');
  if (!output.value) {
    output.value = formatOutput();
  }
  await navigator.clipboard.writeText(output.value);
  $('#copyStatus').textContent = 'Copied to clipboard.';
});

render();
