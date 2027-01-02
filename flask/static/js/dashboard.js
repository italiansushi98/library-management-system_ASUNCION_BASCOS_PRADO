// Draws the four charts. The data comes from dashboard.html.
function getLabels(rows) {
    const labels = [];
    for (const row of rows) {
        labels.push(row.label);
    }
    return labels;
}

function getTotals(rows) {
    const totals = [];
    for (const row of rows) {
        totals.push(row.total);
    }
    return totals;
}

function drawChart(id, type, rows, colors, options) {
    options.maintainAspectRatio = false;
    new Chart(document.getElementById(id), {
        type: type,
        data: {
            labels: getLabels(rows),
            datasets: [{ label: "Total", data: getTotals(rows), backgroundColor: colors,
                         borderColor: type === "line" ? colors : "#ffffff" }]
        },
        options: options
    });
}

const statusColors = { Borrowed: "#257de0", Returned: "#0aac23", Overdue: "#dc3c3d" };
const colors = [];
for (const row of statuses) {
    colors.push(statusColors[row.label]);
}

// whole numbers only, starting at zero
const countAxis = { beginAtZero: true, ticks: { precision: 0 } };
const noLegend = { legend: { display: false } };

drawChart("categoriesChart", "bar", categories, "#257de0",
    { plugins: noLegend, scales: { y: countAxis } });
drawChart("statusChart", "doughnut", statuses, colors, {});
drawChart("topBooksChart", "bar", topBooks, "#257de0",
    { indexAxis: "y", plugins: noLegend, scales: { x: countAxis } });
drawChart("monthlyChart", "line", monthly, "#257de0",
    { plugins: noLegend, scales: { y: countAxis } });
