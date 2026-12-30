// Numbers come from the SQL results that Flask put into the page.
const data = JSON.parse(document.getElementById("dashboardData").textContent);
const flashes = JSON.parse(document.getElementById("flashMessages").textContent);

for (const [category, message] of flashes) {
    Swal.fire({
        icon: category === "success" ? "success" : "info",
        title: "Admin Notice",
        text: message
    });
}

const BLUE = "#257de0";
const STATUS_COLORS = [BLUE, "#0aac23", "#dc3c3d"]; // Borrowed, Returned, Overdue

Chart.defaults.color = "#666666";
Chart.defaults.borderColor = "#e7e7e7";

function draw(id, config) {
    const canvas = document.getElementById(id);
    if (canvas) {                       // no canvas means there is no data yet
        new Chart(canvas, config);
    }
}

const countAxis = { beginAtZero: true, ticks: { precision: 0 } };
const shorten = (text, max) => (text.length > max ? text.slice(0, max - 1) + "…" : text);

function barConfig(series, label, horizontal) {
    const nameAxis = { grid: { display: false } };
    if (horizontal) {
        nameAxis.ticks = {
            autoSkip: false,
            callback(value) {
                // Shorter names on phones, so they are not cut off
                const max = this.chart.width < 420 ? 18 : 28;
                return shorten(this.getLabelForValue(value), max);
            }
        };
    }
    return {
        type: "bar",
        data: {
            labels: series.labels,
            datasets: [{ label, data: series.values, backgroundColor: BLUE,
                         borderRadius: 4, maxBarThickness: 32 }]
        },
        options: {
            indexAxis: horizontal ? "y" : "x",
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: horizontal ? { x: countAxis, y: nameAxis }
                               : { x: nameAxis, y: countAxis }
        }
    };
}

draw("categoriesChart", barConfig(data.categories, "Titles", false));
draw("topBooksChart", barConfig(data.topBooks, "Times borrowed", true));

draw("statusChart", {
    type: "doughnut",
    data: {
        // Counts in the legend, so colour is not the only clue
        labels: data.status.labels.map((name, i) => `${name}: ${data.status.values[i]}`),
        datasets: [{ data: data.status.values, backgroundColor: STATUS_COLORS,
                     borderColor: "#ffffff", borderWidth: 2 }]
    },
    options: {
        maintainAspectRatio: false,
        plugins: {
            legend: { position: "bottom" },
            tooltip: { callbacks: { label: (item) => " " + item.label } }
        }
    }
});

draw("monthlyChart", {
    type: "line",
    data: {
        labels: data.monthly.labels,
        datasets: [{ label: "Borrowings", data: data.monthly.values,
                     borderColor: BLUE, backgroundColor: BLUE,
                     borderWidth: 2, pointRadius: 4 }]
    },
    options: {
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: { legend: { display: false } },
        scales: { x: { grid: { display: false } }, y: countAxis }
    }
});
