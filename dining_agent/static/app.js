const LOCATION_LIBRARY = {
  上海: [
    { name: '静安寺', keywords: ['静安', '寺'] },
    { name: '徐家汇', keywords: ['徐汇', 'xjh'] },
    { name: '上海迪士尼度假区', keywords: ['迪士尼', '迪士尼乐园', '川沙', '浦东新区'] },
    { name: '龙耀路', keywords: ['龙', '龙耀', '龙华', '徐汇滨江'] },
    { name: '人民广场', keywords: ['人民', '广场', '黄浦'] },
    { name: '新天地', keywords: ['新天', '淮海'] },
    { name: '陆家嘴', keywords: ['陆家', '浦东', '金融'] },
    { name: '中山公园', keywords: ['中山', '长宁'] },
    { name: '五角场', keywords: ['五角', '杨浦'] },
    { name: '前滩', keywords: ['前滩', '东方体育中心'] },
    { name: '嘉定新城', keywords: ['嘉定', '新城'] },
    { name: '漕河泾', keywords: ['漕河泾', '漕河', '科技园'] },
    { name: '虹桥火车站', keywords: ['虹桥', '高铁', '火车站'] },
  ],
  北京: [
    { name: '国贸', keywords: ['国贸', 'cbd', '朝阳'] },
    { name: '望京', keywords: ['望京', '酒仙桥'] },
    { name: '中关村', keywords: ['中关村', '海淀', '学院路'] },
    { name: '三里屯', keywords: ['三里屯', '工体'] },
    { name: '西二旗', keywords: ['西二旗', '上地', '软件园'] },
    { name: '回龙观', keywords: ['回龙观', '昌平'] },
    { name: '双井', keywords: ['双井', '劲松'] },
    { name: '大望路', keywords: ['大望路', '华贸'] },
    { name: '亦庄', keywords: ['亦庄', '经开区'] },
    { name: '朝阳公园', keywords: ['朝阳公园', '蓝色港湾'] },
    { name: '五道口', keywords: ['五道口', '清华', '北大'] },
    { name: '西单', keywords: ['西单', '金融街'] },
  ],
  杭州: [
    { name: '西湖', keywords: ['西湖', '湖滨', '断桥'] },
    { name: '钱江新城', keywords: ['钱江新城', '市民中心', '江干'] },
    { name: '滨江区政府', keywords: ['滨江', '区政府', '互联网'] },
    { name: '龙翔桥', keywords: ['龙翔桥', '湖滨银泰'] },
    { name: '武林广场', keywords: ['武林广场', '武林', '拱墅'] },
    { name: '黄龙体育中心', keywords: ['黄龙', '黄龙体育中心', '西溪'] },
    { name: '文三路', keywords: ['文三路', '教工路', '数码港'] },
    { name: '未来科技城', keywords: ['未来科技城', '余杭', '阿里巴巴'] },
    { name: '钱江世纪城', keywords: ['钱江世纪城', '奥体', '萧山'] },
    { name: '下沙大学城', keywords: ['下沙', '大学城', '钱塘'] },
    { name: '湘湖', keywords: ['湘湖', '萧山'] },
    { name: '杭州东站', keywords: ['东站', '杭州东站', '火车东站'] },
  ],
  昆明: [
    { name: '南屏街', keywords: ['南屏街', '顺城', '五华'] },
    { name: '翠湖', keywords: ['翠湖', '云南大学', '五华'] },
    { name: '昆明老街', keywords: ['老街', '昆明老街', '正义坊'] },
    { name: '滇池路', keywords: ['滇池路', '滇池', '西山'] },
    { name: '双桥夜市', keywords: ['双桥', '夜市', '官渡'] },
    { name: '世纪城', keywords: ['世纪城', '官渡', '彩云北路'] },
    { name: '呈贡大学城', keywords: ['呈贡', '大学城', '联大街'] },
    { name: '南亚风情第壹城', keywords: ['南亚', '风情第壹城', '西山'] },
    { name: '同德广场', keywords: ['同德', '广场', '盘龙'] },
    { name: '昆明站', keywords: ['昆明站', '火车站', '北京路'] },
    { name: '昆明南站', keywords: ['昆明南站', '高铁站', '呈贡'] },
    { name: '海埂大坝', keywords: ['海埂', '大坝', '西山'] },
  ],
};

function escapeHtml(value) {
  return String(value || '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function getCurrentCity() {
  return document.getElementById('city').value || '上海';
}

function getCityLocations(city = getCurrentCity()) {
  return LOCATION_LIBRARY[city] || LOCATION_LIBRARY.上海;
}

function getDefaultPeople(city = getCurrentCity()) {
  if (city === '北京') {
    return [
      { name: 'A', location: '国贸', transport_preference: 'subway', max_travel_minutes: 35 },
      { name: 'B', location: '中关村', transport_preference: 'taxi', max_travel_minutes: 30 },
    ];
  }
  if (city === '杭州') {
    return [
      { name: 'A', location: '西湖', transport_preference: 'subway', max_travel_minutes: 35 },
      { name: 'B', location: '钱江新城', transport_preference: 'taxi', max_travel_minutes: 30 },
    ];
  }
  if (city === '昆明') {
    return [
      { name: 'A', location: '南屏街', transport_preference: 'subway', max_travel_minutes: 35 },
      { name: 'B', location: '翠湖', transport_preference: 'taxi', max_travel_minutes: 30 },
    ];
  }
  return [
    { name: 'A', location: '静安寺', transport_preference: 'subway', max_travel_minutes: 35 },
    { name: 'B', location: '徐家汇', transport_preference: 'taxi', max_travel_minutes: 30 },
  ];
}

function updateLocationHint() {
  const hint = document.getElementById('location-hint');
  const city = getCurrentCity();
  if (!hint) {
    return;
  }
  const examples = getCityLocations(city).slice(0, 4).map((item) => item.name).join('、');
  hint.textContent = `当前城市是${city}，会优先搜索高德${city}实时地点；无结果时回退到本地候选，例如：${examples}。`;
}

function personTemplate(index, preset = {}) {
  return `
    <div class="person-card">
      <label>名字
        <input data-field="name" value="${escapeHtml(preset.name || `用户${index + 1}`)}">
      </label>
      <label>位置
        <div class="search-box" data-role="location-search">
          <input
            data-field="location"
            type="text"
            autocomplete="off"
            placeholder="输入位置/商圈"
            value="${escapeHtml(preset.location || '')}"
          >
          <div class="search-suggestions" data-role="suggestions"></div>
        </div>
      </label>
      <label>交通偏好
        <select data-field="transport_preference">
          ${['subway', 'taxi', 'walk', 'bike'].map((option) => `<option value="${option}" ${option === (preset.transport_preference || 'subway') ? 'selected' : ''}>${option}</option>`).join('')}
        </select>
      </label>
      <label>最多接受几分钟
        <input data-field="max_travel_minutes" type="number" min="10" max="90" value="${preset.max_travel_minutes || 35}">
      </label>
    </div>
  `;
}

function renderPeople(presets) {
  const peopleList = document.getElementById('people-list');
  peopleList.innerHTML = presets.map((item, index) => personTemplate(index, item)).join('');
  bindLocationSearches();
}

function addPerson() {
  const peopleList = document.getElementById('people-list');
  const nextIndex = peopleList.children.length;
  const cityLocations = getCityLocations();
  const fallbackLocation = cityLocations[nextIndex % cityLocations.length]?.name || cityLocations[0]?.name || '';
  peopleList.insertAdjacentHTML(
    'beforeend',
    personTemplate(nextIndex, {
      location: fallbackLocation,
      transport_preference: 'subway',
      max_travel_minutes: 35,
    }),
  );
  bindLocationSearches();
}

function splitInput(value) {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}

function collectSelectValues(selectId) {
  const select = document.getElementById(selectId);
  const value = (select.value || '').trim();
  return value ? [value] : [];
}

function readSelectedSuggestion(wrapper) {
  const raw = wrapper.dataset.selectedSuggestion || '';
  if (!raw) {
    return null;
  }
  try {
    return JSON.parse(raw);
  } catch (error) {
    return null;
  }
}

function writeSelectedSuggestion(wrapper, suggestion) {
  wrapper.dataset.selectedSuggestion = JSON.stringify(suggestion || {});
}

function clearSelectedSuggestion(wrapper) {
  delete wrapper.dataset.selectedSuggestion;
}

function findLocalLocationMatches(query) {
  const cityLocations = getCityLocations();
  const normalized = (query || '').trim().toLowerCase();
  if (!normalized) {
    return cityLocations.slice(0, 6).map((item) => ({
      name: item.name,
      district: '',
      address: '',
      subtitle: '本地候选',
    }));
  }

  return cityLocations.filter((item) => {
    const corpus = [item.name, ...item.keywords].join('|').toLowerCase();
    return corpus.includes(normalized);
  }).slice(0, 6).map((item) => ({
    name: item.name,
    district: '',
    address: '',
    subtitle: '本地候选',
  }));
}

function normalizeLocationValue(value, index = 0) {
  const cityLocations = getCityLocations();
  const raw = (value || '').trim();
  if (!raw) {
    return cityLocations[index % cityLocations.length]?.name || cityLocations[0]?.name || '';
  }
  return raw;
}

function renderSuggestionList(wrapper, matches) {
  const panel = wrapper.querySelector('[data-role="suggestions"]');
  if (!matches.length) {
    panel.innerHTML = '<div class="suggestion-empty">没有匹配到，直接输入也可以。</div>';
    panel.classList.add('visible');
    return;
  }

  panel.innerHTML = matches
    .map((item, index) => `
      <button type="button" class="suggestion-item" data-index="${index}" data-value="${item.name}">
        <span class="suggestion-title">${item.name}</span>
        ${item.subtitle ? `<span class="suggestion-subtitle">${item.subtitle}</span>` : ''}
      </button>
    `)
    .join('');
  panel.classList.add('visible');

  panel.querySelectorAll('.suggestion-item').forEach((button) => {
    const suggestion = matches[Number(button.dataset.index || '0')] || null;
    button.addEventListener('mousedown', (event) => {
      event.preventDefault();
      const input = wrapper.querySelector('[data-field="location"]');
      input.value = button.dataset.value;
      if (suggestion) {
        writeSelectedSuggestion(wrapper, suggestion);
      }
      panel.classList.remove('visible');
    });
  });
}

async function fetchRemoteLocationMatches(query) {
  const response = await fetch('/api/location-suggest', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      city: getCurrentCity(),
      keywords: query,
    }),
  });
  const result = await response.json();
  const data = result.data || result;
  return {
    status: data.status || 'failed',
    suggestions: data.suggestions || [],
  };
}

function scheduleSuggestionFetch(wrapper, query) {
  const panel = wrapper.querySelector('[data-role="suggestions"]');
  const trimmed = (query || '').trim();
  window.clearTimeout(Number(wrapper.dataset.timerId || 0));

  if (!trimmed) {
    renderSuggestionList(wrapper, findLocalLocationMatches(''));
    return;
  }

  panel.innerHTML = '<div class="suggestion-empty">正在搜索高德地点...</div>';
  panel.classList.add('visible');

  const requestId = String(Number(wrapper.dataset.requestId || '0') + 1);
  wrapper.dataset.requestId = requestId;

  const timerId = window.setTimeout(async () => {
    try {
      const result = await fetchRemoteLocationMatches(trimmed);
      if (wrapper.dataset.requestId !== requestId) {
        return;
      }
      if (result.status === 'ok' && result.suggestions.length) {
        renderSuggestionList(wrapper, result.suggestions);
        return;
      }
      renderSuggestionList(wrapper, findLocalLocationMatches(trimmed));
    } catch (error) {
      renderSuggestionList(wrapper, findLocalLocationMatches(trimmed));
    }
  }, 220);

  wrapper.dataset.timerId = String(timerId);
}

function bindLocationSearches() {
  document.querySelectorAll('[data-role="location-search"]').forEach((wrapper) => {
    if (wrapper.dataset.bound === '1') {
      return;
    }
    wrapper.dataset.bound = '1';

    const input = wrapper.querySelector('[data-field="location"]');
    const panel = wrapper.querySelector('[data-role="suggestions"]');

    input.addEventListener('focus', () => {
      scheduleSuggestionFetch(wrapper, input.value);
    });

    input.addEventListener('input', () => {
      const selected = readSelectedSuggestion(wrapper);
      if (selected && selected.name !== input.value.trim()) {
        clearSelectedSuggestion(wrapper);
      }
      scheduleSuggestionFetch(wrapper, input.value);
    });

    input.addEventListener('blur', () => {
      window.setTimeout(() => {
        const selected = readSelectedSuggestion(wrapper);
        if (selected && selected.name) {
          input.value = selected.name;
        } else {
          const card = input.closest('.person-card');
          const index = Array.from(document.querySelectorAll('.person-card')).indexOf(card);
          input.value = normalizeLocationValue(input.value, index);
        }
        panel.classList.remove('visible');
      }, 120);
    });
  });
}

function syncLocationsToCity() {
  const cityLocations = getCityLocations();
  const allowedNames = new Set(cityLocations.map((item) => item.name));
  document.querySelectorAll('.person-card').forEach((card, index) => {
    const input = card.querySelector('[data-field="location"]');
    const wrapper = card.querySelector('[data-role="location-search"]');
    if (!input) {
      return;
    }
    if (!allowedNames.has(input.value.trim())) {
      input.value = cityLocations[index % cityLocations.length]?.name || cityLocations[0]?.name || '';
      if (wrapper) {
        clearSelectedSuggestion(wrapper);
      }
    }
  });
  updateLocationHint();
}

function collectPayload() {
  const cards = Array.from(document.querySelectorAll('.person-card'));
  const people = cards.map((card, index) => {
    const wrapper = card.querySelector('[data-role="location-search"]');
    const input = card.querySelector('[data-field="location"]');
    const location = normalizeLocationValue(input.value.trim(), index);
    const selected = wrapper ? readSelectedSuggestion(wrapper) : null;

    return {
      name: card.querySelector('[data-field="name"]').value.trim(),
      location,
      location_hint: selected && selected.name === location ? selected : null,
      transport_preference: card.querySelector('[data-field="transport_preference"]').value,
      max_travel_minutes: Number(card.querySelector('[data-field="max_travel_minutes"]').value || 35),
    };
  });

  return {
    city: document.getElementById('city').value.trim(),
    dining_time: document.getElementById('dining_time').value.trim(),
    budget_per_person: Number(document.getElementById('budget_per_person').value || 120),
    dining_goal: document.getElementById('dining_goal').value,
    people,
    taste_preferences: {
      likes: collectSelectValues('likes'),
      dislikes: collectSelectValues('dislikes'),
      dietary_restrictions: splitInput(document.getElementById('dietary_restrictions').value),
    },
  };
}

function metric(label, value) {
  return `<span class="metric">${label} · ${value}</span>`;
}

function statusTone(value) {
  if (value === '正常') return 'status-ok';
  if (value === '超限') return 'status-limit';
  if (value === '未配置') return 'status-idle';
  return 'status-fail';
}

function resultTone(value) {
  if (value === '启用真实数据') return 'status-ok';
  if (value.includes('回退')) return 'status-limit';
  if (value === '未配置真实数据') return 'status-idle';
  return 'status-fail';
}

function resultStatusLabel(providerStatus = {}) {
  return providerStatus.result_detail || (providerStatus.result_mode === '真实数据' ? '启用真实数据' : '数据失败');
}

function renderResult(data) {
  const container = document.getElementById('result');
  if (!data || !data.recommended_plan) {
    container.innerHTML = `
      <div class="empty-state">
        没找到合适的推荐。可以放宽预算、减少忌口限制，或者补充更多候选店数据。
      </div>
    `;
    return;
  }

  const plan = data.recommended_plan;
  const queueTone = plan.queue_status.need_wait ? 'warning' : 'success';
  const queueText = plan.queue_status.need_wait
    ? `预计等位 ${plan.queue_status.estimated_wait_minutes} 分钟`
    : '大概率可以直接入座';
  const providerStatus = data.provider_status || {};

  container.innerHTML = `
    <article class="result-card wide status-card">
      <p class="section-kicker">Status</p>
      <h3>当前数据状态</h3>
      <div class="status-row">
        <span class="status-pill ${statusTone(providerStatus.amap_map)}">高德地图：${providerStatus.amap_map || '失败'}</span>
        <span class="status-pill ${statusTone(providerStatus.amap_restaurant)}">高德餐厅：${providerStatus.amap_restaurant || '失败'}</span>
        <span class="status-pill ${resultTone(resultStatusLabel(providerStatus))}">当前结果：${resultStatusLabel(providerStatus)}</span>
      </div>
    </article>

    <article class="result-card wide">
      <p class="section-kicker">Recommended</p>
      <h3>${plan.restaurant_name}</h3>
      <p class="small-copy">${plan.area} · ${plan.cuisines.join(' / ')}</p>
      ${metric('人均', `${plan.average_budget} 元`)}
      ${metric('评分', `${plan.rating}`)}
      ${metric('集合点', data.meeting_area.suggested_area)}
      ${metric('数据模式', data.data_source.mode === 'live_amap' ? '高德实时数据' : '本地演示数据')}
      <p class="${queueTone}">${queueText}</p>
      <ul class="list">
        ${plan.reason.map((item) => `<li>${item}</li>`).join('')}
      </ul>
      <p class="small-copy">推荐菜：${plan.recommended_dishes.join('、')}</p>
    </article>

    <article class="result-card">
      <p class="section-kicker">Routes</p>
      <h3>每个人怎么过去</h3>
      <ul class="route-list">
        ${data.transport_plans.map((item) => `
          <li>
            <strong>${item.person}</strong>：从 ${item.from} 出发，${item.route}
            <div class="small-copy">${item.mode} · ${item.duration_minutes} 分钟 · 约 ${item.cost} 元${item.within_limit ? '' : ' · 超出个人时长偏好'}</div>
          </li>
        `).join('')}
      </ul>
    </article>

    <article class="result-card">
      <p class="section-kicker">Fallbacks</p>
      <h3>备选店</h3>
      <ul class="alt-list">
        ${data.alternatives.map((item) => `
          <li>
            <strong>${item.restaurant_name}</strong> · ${item.area} · 人均 ${item.average_budget} 元
            <div class="small-copy">${item.reason} 当前预计等位 ${item.queue_status.estimated_wait_minutes} 分钟。</div>
          </li>
        `).join('')}
      </ul>
    </article>

    <article class="result-card">
      <p class="section-kicker">Notes</p>
      <h3>输入摘要与提醒</h3>
      <p class="small-copy">${data.input_summary.group_size} 人 · ${data.input_summary.dining_time} · 目标 ${data.input_summary.dining_goal}</p>
      <p class="small-copy">偏好：${(data.input_summary.likes || []).join('、') || '未填写'}；忌口：${(data.input_summary.dietary_restrictions || []).join('、') || '无'}</p>
      <p class="small-copy">地图来源：${data.data_source.map_provider === 'amap' ? '高德地图' : '演示数据'}；餐厅来源：${data.data_source.rating_provider === 'amap' ? '高德地图' : '演示数据'}</p>
      ${data.warnings && data.warnings.length ? `
        <ul class="warning-list">
          ${data.warnings.map((item) => `<li>${item}</li>`).join('')}
        </ul>
      ` : '<p class="small-copy">当前没有额外提醒。</p>'}
    </article>
  `;
}

async function runAgent() {
  const button = document.getElementById('run-agent');
  button.disabled = true;
  button.textContent = '生成中...';

  try {
    const response = await fetch('/api/recommend', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(collectPayload()),
    });
    const result = await response.json();
    renderResult(result.data || result);
  } catch (error) {
    document.getElementById('result').innerHTML = `
      <div class="empty-state">请求失败：${error.message}</div>
    `;
  } finally {
    button.disabled = false;
    button.textContent = '生成聚餐方案';
  }
}

renderPeople(getDefaultPeople());
updateLocationHint();

document.getElementById('add-person').addEventListener('click', addPerson);
document.getElementById('city').addEventListener('change', syncLocationsToCity);
document.getElementById('run-agent').addEventListener('click', runAgent);
document.getElementById('result').innerHTML = '<div class="empty-state">点击“生成聚餐方案”，查看推荐店、排队状态和个人交通方案。</div>';
