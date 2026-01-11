/**
 * Golf Stats Charts
 * Uses Chart.js for data visualization
 */

function renderCharts(data) {
    if (!data || !data.dates || data.dates.length === 0) {
        return;
    }

    // Strokes Gained Chart
    const sgCtx = document.getElementById('sgChart');
    if (sgCtx) {
        new Chart(sgCtx, {
            type: 'line',
            data: {
                labels: data.dates.map(d => formatDate(d)),
                datasets: [
                    {
                        label: 'SG: OTT',
                        data: data.sg_ott,
                        borderColor: '#4CAF50',
                        backgroundColor: 'rgba(76, 175, 80, 0.1)',
                        tension: 0.3,
                        fill: false,
                    },
                    {
                        label: 'SG: Approach',
                        data: data.sg_app,
                        borderColor: '#2196F3',
                        backgroundColor: 'rgba(33, 150, 243, 0.1)',
                        tension: 0.3,
                        fill: false,
                    },
                    {
                        label: 'SG: Around Green',
                        data: data.sg_arg,
                        borderColor: '#FF9800',
                        backgroundColor: 'rgba(255, 152, 0, 0.1)',
                        tension: 0.3,
                        fill: false,
                    },
                    {
                        label: 'SG: Putting',
                        data: data.sg_putt,
                        borderColor: '#9C27B0',
                        backgroundColor: 'rgba(156, 39, 176, 0.1)',
                        tension: 0.3,
                        fill: false,
                    },
                    {
                        label: 'SG: Total',
                        data: data.sg_total,
                        borderColor: '#212121',
                        backgroundColor: 'rgba(33, 33, 33, 0.1)',
                        borderWidth: 3,
                        tension: 0.3,
                        fill: false,
                    },
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Strokes Gained Over Time',
                        font: { size: 16 }
                    },
                    legend: {
                        position: 'bottom',
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                    }
                },
                scales: {
                    y: {
                        title: {
                            display: true,
                            text: 'Strokes Gained'
                        },
                        grid: {
                            color: 'rgba(0,0,0,0.1)'
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        }
                    }
                },
                interaction: {
                    mode: 'nearest',
                    axis: 'x',
                    intersect: false
                }
            }
        });
    }

    // Score Chart
    const scoreCtx = document.getElementById('scoreChart');
    if (scoreCtx) {
        // Calculate rolling average
        const rollingAvg = calculateRollingAverage(data.scores, 5);

        new Chart(scoreCtx, {
            type: 'line',
            data: {
                labels: data.dates.map(d => formatDate(d)),
                datasets: [
                    {
                        label: 'Score',
                        data: data.scores,
                        borderColor: '#2e7d32',
                        backgroundColor: 'rgba(46, 125, 50, 0.1)',
                        tension: 0.1,
                        fill: true,
                        pointRadius: 4,
                    },
                    {
                        label: '5-Round Avg',
                        data: rollingAvg,
                        borderColor: '#d32f2f',
                        borderWidth: 2,
                        borderDash: [5, 5],
                        tension: 0.3,
                        fill: false,
                        pointRadius: 0,
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Scoring Trend',
                        font: { size: 16 }
                    },
                    legend: {
                        position: 'bottom',
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `${context.dataset.label}: ${context.raw}`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        title: {
                            display: true,
                            text: 'Score'
                        },
                        reverse: false,
                        grid: {
                            color: 'rgba(0,0,0,0.1)'
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }
}

/**
 * Calculate rolling average for a data series
 */
function calculateRollingAverage(data, window) {
    const result = [];
    for (let i = 0; i < data.length; i++) {
        if (i < window - 1) {
            result.push(null);
        } else {
            const windowData = data.slice(i - window + 1, i + 1).filter(v => v !== null);
            const avg = windowData.reduce((a, b) => a + b, 0) / windowData.length;
            result.push(Math.round(avg * 10) / 10);
        }
    }
    return result;
}

/**
 * Format date for display
 */
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

/**
 * Create a bar chart for SG category comparison
 */
function renderSGComparisonChart(elementId, data) {
    const ctx = document.getElementById(elementId);
    if (!ctx || !data) return;

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['OTT', 'Approach', 'Around Green', 'Putting'],
            datasets: [{
                label: 'Strokes Gained',
                data: [data.sg_ott, data.sg_app, data.sg_arg, data.sg_putt],
                backgroundColor: [
                    'rgba(76, 175, 80, 0.7)',
                    'rgba(33, 150, 243, 0.7)',
                    'rgba(255, 152, 0, 0.7)',
                    'rgba(156, 39, 176, 0.7)',
                ],
                borderColor: [
                    '#4CAF50',
                    '#2196F3',
                    '#FF9800',
                    '#9C27B0',
                ],
                borderWidth: 2,
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: false,
                },
                title: {
                    display: true,
                    text: 'Strokes Gained by Category'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Strokes Gained'
                    }
                }
            }
        }
    });
}
