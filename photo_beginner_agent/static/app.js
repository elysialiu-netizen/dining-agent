function collectPayload() {
  const styles = document.getElementById('styles').value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);

  const issues = Array.from(document.querySelectorAll('.issue-grid input:checked')).map((node) => node.value);

  return {
    scene_type: document.getElementById('scene_type').value,
    platform: document.getElementById('platform').value,
    city: document.getElementById('city').value,
    place_name: document.getElementById('place_name').value,
    theme: document.getElementById('theme').value,
    style_preferences: styles,
    weather: document.getElementById('weather').value,
    time_of_day: document.getElementById('time_of_day').value,
    show_face_preference: document.getElementById('show_face_preference').value,
    has_helper: document.getElementById('has_helper').value === 'true',
    goal: document.getElementById('goal').value,
    photo_count: Number(document.getElementById('photo_count').value || 9),
    current_shot: document.getElementById('current_shot').value,
    crowd_level: document.getElementById('crowd_level').value,
    material_notes: document.getElementById('material_notes').value,
    prefer_grid: document.getElementById('prefer_grid').checked,
    issues,
  };
}

async function run(endpoint) {
  const output = document.getElementById('output');
  output.textContent = '正在生成中...';

  const response = await fetch(endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(collectPayload()),
  });

  const data = await response.json();
  output.textContent = JSON.stringify(data.data || data, null, 2);
}

Array.from(document.querySelectorAll('button[data-endpoint]')).forEach((button) => {
  button.addEventListener('click', () => run(button.dataset.endpoint));
});
