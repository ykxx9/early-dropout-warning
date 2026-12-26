document.addEventListener('DOMContentLoaded', function () {
    // Find the canvas element on the page
    const chartCanvas = document.getElementById('performanceChart');

    // Only proceed if the canvas element actually exists
    if (chartCanvas) {
        // Retrieve the data stored in the data-attributes
        const labels = JSON.parse(chartCanvas.dataset.labels);
        const data = JSON.parse(chartCanvas.dataset.data);

        // Create the new chart instance
        new Chart(chartCanvas.getContext('2d'), {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Contest Score (%)',
                    data: data,
                    backgroundColor: 'rgba(127, 219, 255, 0.3)',
                    borderColor: 'rgba(0, 31, 63, 1)',
                    borderWidth: 2,
                    tension: 0.4,
                    fill: true,
                    pointBackgroundColor: 'rgba(0, 31, 63, 1)'
                }]
            },
            options: {
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            color: '#333' // Text color for y-axis labels
                        }
                    },
                    x: {
                        ticks: {
                            color: '#333' // Text color for x-axis labels
                        }
                    }
                },
                plugins: {
                    legend: {
                        labels: {
                            color: '#333' // Text color for legend
                        }
                    }
                },
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }
});
