// Charting functionality for Budget Tracker using Cytoscape.js and dagre

// Register dagre layout if available
if (typeof cytoscape !== 'undefined' && typeof dagre !== 'undefined') {
    // Dagre is already included via separate script
}

// Chart data and functions
function chartData() {
    return {
        monthlyData: [],
        categoryData: [],
        isLoading: false,
        monthlyChart: null,
        categoryChart: null,
        
        async initCharts() {
            await this.loadChartData();
            this.renderMonthlyChart();
            this.renderCategoryChart();
        },
        
        async loadChartData() {
            this.isLoading = true;
            this.showLoading(true);
            
            try {
                // Load monthly summary data
                const monthlyResponse = await fetch('/analytics/monthly-summary');
                if (!monthlyResponse.ok) throw new Error('Failed to load monthly data');
                this.monthlyData = await monthlyResponse.json();
                
                // Load category breakdown data
                const categoryResponse = await fetch('/analytics/category-breakdown');
                if (!categoryResponse.ok) throw new Error('Failed to load category data');
                this.categoryData = await categoryResponse.json();
                
                this.hideError();
            } catch (error) {
                console.error('Error loading chart data:', error);
                this.showError();
            } finally {
                this.isLoading = false;
                this.showLoading(false);
            }
        },
        
        showLoading(show) {
            const loadingEl = document.getElementById('charts-loading');
            const contentEl = document.getElementById('charts-content');
            
            if (show) {
                loadingEl.classList.remove('hidden');
                contentEl.classList.add('hidden');
            } else {
                loadingEl.classList.add('hidden');
                contentEl.classList.remove('hidden');
            }
        },
        
        showError() {
            document.getElementById('charts-error').classList.remove('hidden');
        },
        
        hideError() {
            document.getElementById('charts-error').classList.add('hidden');
        },
        
        renderMonthlyChart() {
            const container = document.getElementById('monthly-chart');
            
            // Clear previous chart
            container.innerHTML = '';
            
            if (!this.monthlyData || this.monthlyData.length === 0) {
                container.innerHTML = '<div class="flex items-center justify-center h-full text-gray-500">Brak danych do wyświetlenia</div>';
                return;
            }
            
            // Prepare data for Cytoscape - create a node for each month
            const elements = [];
            
            // Find max value for scaling
            const maxValue = Math.max(...this.monthlyData.map(item => item.total));
            
            // Create nodes for each month with connections to show trend
            this.monthlyData.forEach((item, index) => {
                elements.push({
                    data: { 
                        id: `month-${index}`, 
                        label: `${item.month}/${item.year.slice(2)}\n${item.total.toFixed(2)} zł`,
                        amount: item.total,
                        month: item.month,
                        year: item.year
                    },
                    position: { 
                        x: index * 150, 
                        y: 300 - (maxValue > 0 ? (item.total / maxValue) * 200 : 0)
                    }
                });
                
                // Add connection to next month if exists
                if (index < this.monthlyData.length - 1) {
                    elements.push({
                        data: { 
                            id: `edge-${index}`, 
                            source: `month-${index}`, 
                            target: `month-${index + 1}`
                        }
                    });
                }
            });
            
            // Destroy previous chart if exists
            if (this.monthlyChart) {
                this.monthlyChart.destroy();
            }
            
            // Initialize Cytoscape for monthly trend chart
            this.monthlyChart = cytoscape({
                container: container,
                elements: elements,
                style: [
                    {
                        selector: 'node',
                        style: {
                            'background-color': '#3B82F6',
                            'label': 'data(label)',
                            'color': '#000',
                            'text-valign': 'bottom',
                            'text-halign': 'center',
                            'text-wrap': 'wrap',
                            'width': '60px',
                            'height': '40px',
                            'font-size': '12px'
                        }
                    },
                    {
                        selector: 'edge',
                        style: {
                            'width': 3,
                            'line-color': '#9DBAF2',
                            'target-arrow-color': '#9DBAF2',
                            'target-arrow-shape': 'triangle',
                            'curve-style': 'bezier'
                        }
                    }
                ],
                layout: {
                    name: 'preset'
                },
                userPanningEnabled: true,
                boxSelectionEnabled: false,
                selectionType: 'single'
            });
        },
        
        renderCategoryChart() {
            const container = document.getElementById('category-chart');
            
            // Clear previous chart
            container.innerHTML = '';
            
            if (!this.categoryData || this.categoryData.length === 0) {
                container.innerHTML = '<div class="flex items-center justify-center h-full text-gray-500">Brak danych do wyświetlenia</div>';
                return;
            }
            
            // Prepare data for Cytoscape - create a pie chart-like structure
            const elements = [];
            
            // Create a central node
            elements.push({
                data: { id: 'center', label: 'Wydatki' },
                position: { x: 300, y: 200 }
            });
            
            // Create nodes for each category arranged in a circle
            const centerX = 300;
            const centerY = 200;
            const radius = 120;
            
            this.categoryData.forEach((item, index) => {
                // Position in circle
                const angle = (index / this.categoryData.length) * 2 * Math.PI;
                const x = centerX + radius * Math.cos(angle);
                const y = centerY + radius * Math.sin(angle);
                
                elements.push({
                    data: { 
                        id: `category-${index}`, 
                        label: `${item.category}\n${item.percentage}%`,
                        color: item.color || '#CCCCCC',
                        amount: item.amount,
                        percentage: item.percentage
                    },
                    position: { x: x, y: y }
                });
                
                // Connect to center
                elements.push({
                    data: { 
                        id: `connection-${index}`, 
                        source: 'center', 
                        target: `category-${index}`,
                        color: item.color || '#CCCCCC'
                    }
                });
            });
            
            // Destroy previous chart if exists
            if (this.categoryChart) {
                this.categoryChart.destroy();
            }
            
            // Initialize Cytoscape for category breakdown chart
            this.categoryChart = cytoscape({
                container: container,
                elements: elements,
                style: [
                    {
                        selector: 'node[id = "center"]',
                        style: {
                            'background-color': '#E5E7EB',
                            'label': 'data(label)',
                            'color': '#000',
                            'text-valign': 'center',
                            'text-halign': 'center',
                            'width': '50px',
                            'height': '50px'
                        }
                    },
                    {
                        selector: 'node[id != "center"]',
                        style: {
                            'background-color': 'data(color)',
                            'label': 'data(label)',
                            'color': '#fff',
                            'text-valign': 'center',
                            'text-halign': 'center',
                            'text-wrap': 'wrap',
                            'font-size': '10px',
                            'width': 'data(percentage)',
                            'height': 'data(percentage)'
                        }
                    },
                    {
                        selector: 'edge',
                        style: {
                            'line-color': 'data(color)',
                            'target-arrow-color': 'data(color)',
                            'target-arrow-shape': 'none',
                            'curve-style': 'bezier',
                            'width': 2
                        }
                    }
                ],
                layout: {
                    name: 'preset'
                },
                userPanningEnabled: false,
                boxSelectionEnabled: false
            });
        },
        
        async refreshCharts() {
            await this.loadChartData();
            this.renderMonthlyChart();
            this.renderCategoryChart();
        }
    };
}

// HTMX event listeners for chart updates
document.addEventListener('DOMContentLoaded', function() {
    // Set up HTMX event listener for refreshing charts after expense operations
    document.body.addEventListener('htmx:afterOnLoad', function(evt) {
        // Refresh charts after expense operations
        if (evt.detail.pathInfo && evt.detail.pathInfo.requestPath && 
            (evt.detail.pathInfo.requestPath.includes('/expenses') || 
             evt.detail.pathInfo.requestPath.includes('/analytics'))) {
            // Add a small delay to ensure database is updated
            setTimeout(() => {
                const chartComponent = document.querySelector('#charts-container');
                if (chartComponent && chartComponent.__x && chartComponent.__x.$data) {
                    chartComponent.__x.$data.refreshCharts();
                }
            }, 500);
        }
    });
});