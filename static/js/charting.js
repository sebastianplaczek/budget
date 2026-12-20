// Charting functionality for Budget Tracker

// Chart data and functions
function chartData() {
    return {
        monthlyData: [],
        categoryData: [],
        isLoading: false,
        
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
            
            // Create chart elements
            const chartContainer = document.createElement('div');
            chartContainer.className = 'flex items-end h-full space-x-2 mt-4';
            
            // Find maximum value for scaling
            const maxValue = Math.max(...this.monthlyData.map(item => item.total));
            
            this.monthlyData.forEach(item => {
                const barContainer = document.createElement('div');
                barContainer.className = 'flex flex-col items-center flex-1';
                
                // Amount label
                const amountLabel = document.createElement('div');
                amountLabel.className = 'text-xs text-gray-600 mb-1';
                amountLabel.textContent = `${item.total.toFixed(2)} zł`;
                
                // Bar
                const bar = document.createElement('div');
                bar.className = 'w-full bg-blue-500 rounded-t';
                const heightPercent = maxValue > 0 ? (item.total / maxValue) * 100 : 0;
                bar.style.height = `${Math.max(heightPercent, 5)}%`; // Minimum 5% height
                
                // Month label
                const monthLabel = document.createElement('div');
                monthLabel.className = 'text-xs text-gray-600 mt-1';
                monthLabel.textContent = `${item.month}/${item.year}`;
                
                barContainer.appendChild(amountLabel);
                barContainer.appendChild(bar);
                barContainer.appendChild(monthLabel);
                chartContainer.appendChild(barContainer);
            });
            
            container.appendChild(chartContainer);
        },
        
        renderCategoryChart() {
            const container = document.getElementById('category-chart');
            
            // Clear previous chart
            container.innerHTML = '';
            
            if (!this.categoryData || this.categoryData.length === 0) {
                container.innerHTML = '<div class="flex items-center justify-center h-full text-gray-500">Brak danych do wyświetlenia</div>';
                return;
            }
            
            // Create chart elements
            const chartContainer = document.createElement('div');
            chartContainer.className = 'space-y-3';
            
            this.categoryData.forEach(item => {
                const row = document.createElement('div');
                row.className = 'flex items-center';
                
                // Category name
                const categoryName = document.createElement('div');
                categoryName.className = 'w-32 text-sm font-medium text-gray-700 truncate';
                categoryName.textContent = item.category;
                
                // Progress bar container
                const progressContainer = document.createElement('div');
                progressContainer.className = 'flex-1 ml-2';
                
                const progressBarOuter = document.createElement('div');
                progressBarOuter.className = 'h-4 bg-gray-200 rounded-full overflow-hidden';
                
                const progressBarInner = document.createElement('div');
                progressBarInner.className = 'h-full rounded-full';
                progressBarInner.style.width = `${item.percentage}%`;
                progressBarInner.style.backgroundColor = item.color || '#3B82F6'; // Default blue
                
                progressBarOuter.appendChild(progressBarInner);
                
                // Percentage label
                const percentageLabel = document.createElement('div');
                percentageLabel.className = 'w-16 text-right text-sm text-gray-600';
                percentageLabel.textContent = `${item.percentage.toFixed(1)}%`;
                
                progressContainer.appendChild(progressBarOuter);
                
                row.appendChild(categoryName);
                row.appendChild(progressContainer);
                row.appendChild(percentageLabel);
                chartContainer.appendChild(row);
            });
            
            container.appendChild(chartContainer);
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
    // Initialize charts when the page loads
    if (typeof chartData !== 'undefined') {
        // Set up HTMX event listener for refreshing charts after expense operations
        document.body.addEventListener('htmx:afterOnLoad', function(evt) {
            // Refresh charts after expense operations
            if (evt.detail.pathInfo && evt.detail.pathInfo.requestPath && 
                (evt.detail.pathInfo.requestPath.includes('/expenses') || 
                 evt.detail.pathInfo.requestPath.includes('/analytics'))) {
                // Add a small delay to ensure database is updated
                setTimeout(() => {
                    const chartComponent = document.querySelector('#charts-container');
                    if (chartComponent && chartComponent.__x) {
                        chartComponent.__x.$data.refreshCharts();
                    }
                }, 500);
            }
        });
    }
});