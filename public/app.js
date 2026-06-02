/* 
   ==========================================================================
   app.js
   ==========================================================================
   Interactive Bond Dashboard Orchestration, Charting, and Dual Engines
   ==========================================================================
*/

// Configuration and State
const BASE_URL = window.location.origin;
let apiMode = "detecting"; // "detecting", "online" (FastAPI), "sandboxed" (offline client)
let fredRate = 0.045; // Default fallback YTM from FRED
let chartCashflows = null;
let chartYieldCurve = null;

// DOM Elements
const engineStatus = document.getElementById("engine-status");
const statusText = engineStatus.querySelector(".status-text");

// Inputs
const inputFaceValue = document.getElementById("face-value");
const inputCouponRate = document.getElementById("coupon-rate");
const inputMaturity = document.getElementById("maturity");
const inputFrequency = document.getElementById("frequency");
const inputYtm = document.getElementById("ytm");
const inputFredToggle = document.getElementById("live-fred-toggle");

// Value Displays
const displayFaceValue = document.getElementById("face-value-val");
const displayCouponRate = document.getElementById("coupon-rate-val");
const displayMaturity = document.getElementById("maturity-val");
const displayYtm = document.getElementById("ytm-val");
const ytmGroup = document.getElementById("ytm-group");

// KPI displays
const kpiPrice = document.getElementById("kpi-price");
const kpiPremiumLabel = document.getElementById("kpi-premium-label");
const kpiDuration = document.getElementById("kpi-duration");
const kpiSpeedup = document.getElementById("kpi-speedup");
const kpiSpeedupDetail = document.getElementById("kpi-speedup-detail");
const kpiPeriods = document.getElementById("kpi-periods");
const kpiPeriodsLabel = document.getElementById("kpi-periods-label");

// Benchmarking elements
const speedWinBadge = document.getElementById("speed-win-badge");
const opsHornerEl = document.getElementById("ops-horner");
const opsNaiveEl = document.getElementById("ops-naive");
const timeHornerEl = document.getElementById("time-horner");
const timeNaiveEl = document.getElementById("time-naive");
const barHorner = document.getElementById("bar-horner");
const barNaive = document.getElementById("bar-naive");

// Table & FRED Elements
const tableCollapser = document.getElementById("table-collapser");
const tableToggleIcon = document.getElementById("table-toggle-icon");
const tableWrapper = document.getElementById("cashflow-table-wrapper");
const tableBody = document.getElementById("cash-flow-rows");
const tableTotalLen = document.getElementById("table-total-len");
const tableTotalCfs = document.getElementById("table-total-cfs");
const tableTotalPv = document.getElementById("table-total-pv");
const tableTotalWeight = document.getElementById("table-total-weight");
const fredInfo = document.getElementById("fred-info");
const fredRateDisplay = document.getElementById("fred-rate-display");


// ── 1. Initialization ────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", async () => {
    // Check Backend Server Status
    await checkEngineStatus();
    
    // Wire up events
    setupEventListeners();
    
    // Initial calculation and drawing
    recalculate();
});

// Detect whether backend server API is online
async function checkEngineStatus() {
    try {
        const res = await fetch(`${BASE_URL}/api/status`, { timeout: 3000 });
        if (res.ok) {
            const data = await res.json();
            if (data.status === "online") {
                setEngineMode("online");
                return;
            }
        }
        setEngineMode("sandboxed");
    } catch (e) {
        setEngineMode("sandboxed");
    }
}

function setEngineMode(mode) {
    apiMode = mode;
    engineStatus.className = "status-badge " + mode;
    
    if (mode === "online") {
        statusText.innerHTML = '<i class="fa-brands fa-python"></i> PYTHON FASTAPI ONLINE';
    } else {
        statusText.innerHTML = '<i class="fa-solid fa-microchip"></i> CLIENT SANDBOX ACTIVE';
    }
}

// ── 2. Event Handlers ────────────────────────────────────────────────────────

function setupEventListeners() {
    const inputs = [inputFaceValue, inputCouponRate, inputMaturity, inputFrequency, inputYtm];
    
    // Live update slider text displays
    inputFaceValue.addEventListener("input", (e) => {
        displayFaceValue.innerText = `$${Number(e.target.value).toLocaleString()}`;
        recalculate();
    });
    
    inputCouponRate.addEventListener("input", (e) => {
        displayCouponRate.innerText = `${Number(e.target.value).toFixed(2)}%`;
        recalculate();
    });
    
    inputMaturity.addEventListener("input", (e) => {
        displayMaturity.innerText = `${e.target.value} yrs`;
        recalculate();
    });
    
    inputFrequency.addEventListener("change", () => {
        recalculate();
    });
    
    inputYtm.addEventListener("input", (e) => {
        displayYtm.innerText = `${Number(e.target.value).toFixed(2)}%`;
        recalculate();
    });
    
    // FRED Live rate toggle
    inputFredToggle.addEventListener("change", async (e) => {
        if (e.target.checked) {
            fredInfo.classList.remove("hidden");
            fredRateDisplay.innerText = "Fetching...";
            ytmGroup.style.opacity = "0.5";
            inputYtm.disabled = true;
            
            // Fetch GS10 rate
            const rate = await fetchFredRate();
            fredRate = rate;
            fredRateDisplay.innerText = `${(rate * 100).toFixed(4)}%`;
            
            // Force YTM value to equal FRED rate
            inputYtm.value = (rate * 100).toFixed(2);
            displayYtm.innerText = `${(rate * 100).toFixed(2)}%`;
            recalculate();
        } else {
            fredInfo.classList.add("hidden");
            ytmGroup.style.opacity = "1";
            inputYtm.disabled = false;
            recalculate();
        }
    });

    // Expandable cash flow table
    tableCollapser.addEventListener("click", () => {
        const isCollapsed = tableWrapper.classList.toggle("collapsed");
        tableToggleIcon.style.transform = isCollapsed ? "rotate(180deg)" : "rotate(0deg)";
    });
}

// Fetch live FRED yield via Backend API
async function fetchFredRate() {
    try {
        const res = await fetch(`${BASE_URL}/api/gs10`);
        if (res.ok) {
            const data = await res.json();
            return data.rate;
        }
    } catch (e) {
        console.warn("FRED API request failed, utilizing fallback rate.");
    }
    return 0.045; // 4.5% fallback YTM
}

// ── 3. Orchestrated Recalculation (Dual Engine) ──────────────────────────────

async function recalculate() {
    const faceValue = parseFloat(inputFaceValue.value);
    const couponRate = parseFloat(inputCouponRate.value) / 100.0;
    const maturity = parseInt(inputMaturity.value);
    const frequency = parseInt(inputFrequency.value);
    const ytm = parseFloat(inputYtm.value) / 100.0;
    
    let result = null;
    
    // ── Engine Selector ──
    if (apiMode === "online") {
        result = await calculateViaBackend(faceValue, couponRate, maturity, frequency, ytm);
    } 
    
    // Fall back to client calculation if API is sandboxed or returned error
    if (!result || result.status === "error") {
        result = calculateViaClientJS(faceValue, couponRate, maturity, frequency, ytm);
    }
    
    // ── Update Dashboard Metrics ──
    updateUI(result, faceValue, frequency);
}

// API Calculation Mode
async function calculateViaBackend(faceValue, couponRate, maturity, frequency, ytm) {
    try {
        const params = new URLSearchParams({
            face_value: faceValue,
            coupon_rate: couponRate,
            years_to_maturity: maturity,
            frequency: frequency,
            annual_yield: ytm
        });
        const res = await fetch(`${BASE_URL}/api/price?${params.toString()}`);
        if (res.ok) {
            return await res.json();
        }
    } catch (e) {
        console.warn("Backend API calculation failed; transitioning back to local browser sandbox.", e);
        setEngineMode("sandboxed");
    }
    return null;
}

// JS Local Sandbox Mode (Exact replica of normalizer.py + horner_engine.py math)
function calculateViaClientJS(faceValue, couponRate, maturity, frequency, ytm) {
    const totalPeriods = maturity * frequency;
    const annualCouponAmount = faceValue * couponRate;
    const couponPerPeriod = annualCouponAmount / frequency;
    const rPeriod = ytm / frequency;
    
    // Build cash-flow schedule (normalizer.py logic)
    const cashFlows = Array(totalPeriods).fill(couponPerPeriod);
    cashFlows[totalPeriods - 1] += faceValue;
    
    const x = 1.0 / (1.0 + rPeriod);
    
    // 1. Horner pricing algorithm (O(n))
    let acc = 0.0;
    let opsHorner = 0;
    for (let i = totalPeriods - 1; i >= 0; i--) {
        acc = acc * x + cashFlows[i];
        opsHorner++;
    }
    const priceHorner = acc * x;
    opsHorner++; // final multiply
    
    // 2. Naive pricing algorithm (O(n²))
    let priceNaive = 0.0;
    let opsNaive = 0;
    for (let t = 1; t <= totalPeriods; t++) {
        const discount = Math.pow(x, t);
        priceNaive += cashFlows[t - 1] * discount;
        opsNaive += t + 2; // t conceptual multiplies for pow + 1 mult + 1 add
    }
    
    // 3. Macaulay Duration
    let weightedSum = 0.0;
    const pvs = [];
    const discountFactors = [];
    for (let t = 1; t <= totalPeriods; t++) {
        const df = Math.pow(x, t);
        const pv = cashFlows[t - 1] * df;
        pvs.push(pv);
        discountFactors.push(df);
        weightedSum += t * pv;
    }
    const macaulayDurationPeriods = weightedSum / priceHorner;
    
    // 4. Benchmarking Timing Simulator in JavaScript
    // We execute both pricing loops 10,000 times to record actual micro-second averages
    const loops = 10000;
    
    const t0 = performance.now();
    for (let l = 0; l < loops; l++) {
        let a = 0.0;
        for (let i = totalPeriods - 1; i >= 0; i--) {
            a = a * x + cashFlows[i];
        }
        let p = a * x;
    }
    const t1 = performance.now();
    const timeHornerUs = ((t1 - t0) / loops) * 1000.0;
    
    const t2 = performance.now();
    for (let l = 0; l < loops; l++) {
        let p = 0.0;
        for (let t = 1; t <= totalPeriods; t++) {
            p += cashFlows[t - 1] * Math.pow(x, t);
        }
    }
    const t3 = performance.now();
    const timeNaiveUs = ((t3 - t2) / loops) * 1000.0;
    
    return {
        status: "success",
        price_horner: priceHorner,
        price_naive: priceNaive,
        macaulay_duration_periods: macaulayDurationPeriods,
        macaulay_duration_years: macaulayDurationPeriods / frequency,
        ops_horner: opsHorner,
        ops_naive: opsNaive,
        time_horner_us: timeHornerUs,
        time_naive_us: timeNaiveUs,
        speedup: timeNaiveUs / timeHornerUs,
        n_periods: totalPeriods,
        r_period: rPeriod,
        cash_flows: cashFlows,
        pvs: pvs,
        discount_factors: discountFactors
    };
}


// ── 4. UI Updating & Rendering ───────────────────────────────────────────────

function updateUI(result, faceValue, frequency) {
    // 1. KPI Panel Update
    const price = result.price_horner;
    kpiPrice.innerText = `$${price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    
    const premium = price - faceValue;
    if (premium > 0) {
        kpiPremiumLabel.className = "kpi-subtext text-emerald";
        kpiPremiumLabel.innerText = `+$${premium.toFixed(2)} Premium vs Par`;
    } else if (premium < 0) {
        kpiPremiumLabel.className = "kpi-subtext text-orange";
        kpiPremiumLabel.innerText = `-$${Math.abs(premium).toFixed(2)} Discount vs Par`;
    } else {
        kpiPremiumLabel.className = "kpi-subtext text-muted";
        kpiPremiumLabel.innerText = "Trading at Par";
    }
    
    kpiDuration.innerText = `${result.macaulay_duration_years.toFixed(4)} yrs`;
    kpiPeriods.innerText = result.n_periods;
    
    const freqLabels = { 1: "Annual", 2: "Semi-Annual", 4: "Quarterly", 12: "Monthly" };
    kpiPeriodsLabel.innerText = `${freqLabels[frequency] || "Period"} periods`;
    
    // Speedup metric animation hook
    const speed = result.speedup;
    kpiSpeedup.innerText = `${speed.toFixed(2)}x`;
    kpiSpeedupDetail.innerText = `Horner vs O(n²) power sum`;
    
    // 2. Benchmarking Panel updates
    opsHornerEl.innerText = `${result.ops_horner} FLOATING-POINT OPS`;
    opsNaiveEl.innerText = `${result.ops_naive} FLOATING-POINT OPS`;
    timeHornerEl.innerText = `${result.time_horner_us.toFixed(3)} µs`;
    timeNaiveEl.innerText = `${result.time_naive_us.toFixed(3)} µs`;
    
    const speedRatioPct = (speed * 100).toFixed(0);
    speedWinBadge.innerText = `Horner is ${speedRatioPct}% faster`;
    
    // Scale timing meters
    const maxTime = Math.max(result.time_horner_us, result.time_naive_us);
    if (maxTime > 0) {
        const hornerPct = (result.time_horner_us / maxTime) * 100;
        const naivePct = (result.time_naive_us / maxTime) * 100;
        barHorner.style.width = `${Math.max(hornerPct, 8)}%`; // minimum width of 8% for visibility
        barNaive.style.width = `${Math.max(naivePct, 8)}%`;
    }

    // 3. Render Table
    renderCashFlowTable(result, frequency);

    // 4. Draw Charts
    renderCashFlowChart(result.cash_flows, result.pvs, frequency);
    renderPriceYieldCurve(result, faceValue, frequency);
}

// Generate schedule list
function renderCashFlowTable(result, frequency) {
    let rowsHTML = "";
    const freqLabel = { 1: "Year", 2: "Half-Year", 4: "Quarter", 12: "Month" }[frequency] || "Period";
    let totalCfs = 0.0;
    let totalWeight = 0.0;
    
    for (let t = 1; t <= result.n_periods; t++) {
        const cf = result.cash_flows[t - 1];
        const pv = result.pvs[t - 1];
        const wt = t * pv;
        
        totalCfs += cf;
        totalWeight += wt;
        
        rowsHTML += `
            <tr>
                <td>${freqLabel} ${t}</td>
                <td>${(t / frequency).toFixed(2)} yrs</td>
                <td>$${cf.toFixed(2)}</td>
                <td>$${pv.toFixed(2)}</td>
                <td class="text-muted">${wt.toFixed(4)}</td>
            </tr>
        `;
    }
    
    tableBody.innerHTML = rowsHTML;
    
    // Totals
    tableTotalLen.innerText = `${(result.n_periods / frequency).toFixed(2)} yrs`;
    tableTotalCfs.innerText = `$${totalCfs.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    tableTotalPv.innerText = `$${result.price_horner.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    tableTotalWeight.innerText = totalWeight.toFixed(4);
}

// ── 5. Chart.js Custom Render Methods ────────────────────────────────────────

function renderCashFlowChart(cashFlows, pvs, frequency) {
    const labels = cashFlows.map((_, i) => {
        const suffix = { 1: "Y", 2: "H", 4: "Q", 12: "M" }[frequency] || "P";
        return `${i + 1}${suffix}`;
    });
    
    const ctx = document.getElementById("cashflowsChart").getContext("2d");
    
    if (chartCashflows) {
        chartCashflows.destroy();
    }
    
    // Create modern glow gradients
    const gradCf = ctx.createLinearGradient(0, 0, 0, 250);
    gradCf.addColorStop(0, "rgba(14, 165, 233, 0.85)");
    gradCf.addColorStop(1, "rgba(14, 165, 233, 0.1)");
    
    const gradPv = ctx.createLinearGradient(0, 0, 0, 250);
    gradPv.addColorStop(0, "rgba(168, 85, 247, 0.85)");
    gradPv.addColorStop(1, "rgba(168, 85, 247, 0.1)");
    
    chartCashflows = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Cash Flow',
                    data: cashFlows,
                    backgroundColor: gradCf,
                    borderColor: '#0ea5e9',
                    borderWidth: 1.5,
                    borderRadius: 4,
                    barPercentage: 0.75,
                    categoryPercentage: 0.65
                },
                {
                    label: 'Present Value (PV)',
                    data: pvs,
                    backgroundColor: gradPv,
                    borderColor: '#a855f7',
                    borderWidth: 1.5,
                    borderRadius: 4,
                    barPercentage: 0.75,
                    categoryPercentage: 0.65
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {
                        color: '#94a3b8',
                        font: { family: 'Plus Jakarta Sans', size: 11 }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.dataset.label}: $${context.raw.toFixed(2)}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.03)' },
                    ticks: { color: '#64748b', font: { family: 'Outfit', size: 10 } }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.03)' },
                    ticks: {
                        color: '#64748b',
                        font: { family: 'Outfit', size: 10 },
                        callback: (v) => `$${v}`
                    }
                }
            }
        }
    });
}

function renderPriceYieldCurve(result, faceValue, frequency) {
    const currentYtm = parseFloat(inputYtm.value);
    const couponRate = parseFloat(inputCouponRate.value);
    const maturity = parseInt(inputMaturity.value);
    
    // Generate pricing data across YTM scale (0.5% to 20%)
    const yields = [];
    const prices = [];
    
    for (let y = 0.5; y <= 22.0; y += 0.5) {
        yields.push(y);
        
        // Solve pricing via browser engine fallback for each yield coordinate
        const testYtm = y / 100.0;
        const resTest = calculateViaClientJS(faceValue, couponRate / 100.0, maturity, frequency, testYtm);
        prices.push(resTest.price_horner);
    }
    
    const ctx = document.getElementById("priceYieldChart").getContext("2d");
    
    if (chartYieldCurve) {
        chartYieldCurve.destroy();
    }
    
    const gradLine = ctx.createLinearGradient(0, 0, 250, 0);
    gradLine.addColorStop(0, "#0ea5e9");
    gradLine.addColorStop(1, "#a855f7");
    
    chartYieldCurve = new Chart(ctx, {
        type: 'line',
        data: {
            labels: yields,
            datasets: [
                {
                    label: 'Bond Price ($)',
                    data: prices,
                    borderColor: gradLine,
                    borderWidth: 2.5,
                    pointRadius: 0,
                    fill: false,
                    tension: 0.3
                },
                {
                    label: 'Current coordinate',
                    data: yields.map((y) => Math.abs(y - currentYtm) < 0.26 ? result.price_horner : null),
                    pointBackgroundColor: '#ef4444',
                    pointBorderColor: '#ffffff',
                    pointBorderWidth: 2,
                    pointRadius: 6,
                    pointHoverRadius: 8,
                    showLine: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        title: (context) => `YTM: ${context[0].label}%`,
                        label: (context) => `Price: $${context.raw.toLocaleString(undefined, { maximumFractionDigits: 2 })}`
                    }
                }
            },
            scales: {
                x: {
                    type: 'category',
                    grid: { color: 'rgba(255,255,255,0.02)' },
                    ticks: {
                        color: '#64748b',
                        font: { family: 'Outfit', size: 10 },
                        callback: function(val, index) {
                            return index % 4 === 0 ? `${yields[index]}%` : '';
                        }
                    }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.03)' },
                    ticks: {
                        color: '#64748b',
                        font: { family: 'Outfit', size: 10 },
                        callback: (v) => `$${v}`
                    }
                }
            }
        }
    });
}
