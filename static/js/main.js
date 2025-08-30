// Pathfinder Club Management System - Main JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Auto-hide alerts after 5 seconds
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);

    // Form validation enhancement
    const forms = document.querySelectorAll('.needs-validation');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });

    // Age calculation for birth date fields
    const birthDateInputs = document.querySelectorAll('input[name="birth_date"]');
    birthDateInputs.forEach(function(input) {
        input.addEventListener('change', function() {
            const birthDate = new Date(this.value);
            const today = new Date();
            const age = Math.floor((today - birthDate) / (365.25 * 24 * 60 * 60 * 1000));
            
            // Find age display element and update
            const ageDisplay = this.parentNode.parentNode.querySelector('.age-display');
            if (ageDisplay) {
                ageDisplay.textContent = age + ' anos';
            }
        });
    });

    // Search functionality enhancement
    const searchInputs = document.querySelectorAll('input[type="search"], input[name="search"]');
    searchInputs.forEach(function(input) {
        let searchTimeout;
        input.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(function() {
                // Auto-submit search form after 500ms of no typing
                const form = input.closest('form');
                if (form && input.value.length >= 3) {
                    form.submit();
                }
            }, 500);
        });
    });

    // Table sorting functionality
    const tableHeaders = document.querySelectorAll('th[data-sort]');
    tableHeaders.forEach(function(header) {
        header.style.cursor = 'pointer';
        header.innerHTML += ' <i class="fas fa-sort text-muted"></i>';
        
        header.addEventListener('click', function() {
            const table = this.closest('table');
            const tbody = table.querySelector('tbody');
            const rows = Array.from(tbody.querySelectorAll('tr'));
            const column = this.dataset.sort;
            const isAscending = !this.classList.contains('asc');
            
            // Remove sort indicators from other headers
            tableHeaders.forEach(h => {
                h.classList.remove('asc', 'desc');
                h.querySelector('i').className = 'fas fa-sort text-muted';
            });
            
            // Add sort indicator to current header
            this.classList.add(isAscending ? 'asc' : 'desc');
            this.querySelector('i').className = isAscending ? 'fas fa-sort-up' : 'fas fa-sort-down';
            
            // Sort rows
            rows.sort((a, b) => {
                const aVal = a.children[parseInt(column)].textContent.trim();
                const bVal = b.children[parseInt(column)].textContent.trim();
                
                if (isAscending) {
                    return aVal.localeCompare(bVal);
                } else {
                    return bVal.localeCompare(aVal);
                }
            });
            
            // Reorder table rows
            rows.forEach(row => tbody.appendChild(row));
        });
    });

    // Loading states for forms
    const forms_with_loading = document.querySelectorAll('form[data-loading]');
    forms_with_loading.forEach(function(form) {
        form.addEventListener('submit', function() {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Salvando...';
                submitBtn.disabled = true;
            }
            form.classList.add('loading');
        });
    });

    // Progress bar animation
    const progressBars = document.querySelectorAll('.progress-bar');
    progressBars.forEach(function(bar) {
        const targetWidth = bar.style.width;
        bar.style.width = '0%';
        setTimeout(() => {
            bar.style.transition = 'width 1s ease-in-out';
            bar.style.width = targetWidth;
        }, 100);
    });

    // Card hover effects
    const cards = document.querySelectorAll('.card[data-hover]');
    cards.forEach(function(card) {
        card.addEventListener('mouseenter', function() {
            this.classList.add('shadow-lg');
        });
        
        card.addEventListener('mouseleave', function() {
            this.classList.remove('shadow-lg');
        });
    });

    // Confirmation dialogs
    const deleteButtons = document.querySelectorAll('[data-confirm]');
    deleteButtons.forEach(function(button) {
        button.addEventListener('click', function(event) {
            const message = this.dataset.confirm || 'Tem certeza que deseja continuar?';
            if (!confirm(message)) {
                event.preventDefault();
                return false;
            }
        });
    });

    // Print functionality
    window.printReport = function() {
        window.print();
    };

    // Export functionality placeholders
    window.exportToExcel = function() {
        showNotification('Funcionalidade de exportação para Excel em desenvolvimento', 'info');
    };

    window.exportToPDF = function() {
        showNotification('Funcionalidade de exportação para PDF em desenvolvimento', 'info');
    };

    // Show notification function
    function showNotification(message, type = 'info') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(alertDiv);
        
        // Auto-remove after 3 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.parentNode.removeChild(alertDiv);
            }
        }, 3000);
    }

    // Dashboard statistics animation
    const statNumbers = document.querySelectorAll('.card-title h4, .h4');
    statNumbers.forEach(function(number) {
        const finalValue = parseInt(number.textContent);
        if (!isNaN(finalValue) && finalValue > 0) {
            let currentValue = 0;
            const increment = Math.ceil(finalValue / 20);
            const timer = setInterval(() => {
                currentValue += increment;
                if (currentValue >= finalValue) {
                    currentValue = finalValue;
                    clearInterval(timer);
                }
                number.textContent = currentValue;
            }, 50);
        }
    });

    // Member type dependent fields
    const memberTypeSelect = document.querySelector('select[name="member_type"]');
    if (memberTypeSelect) {
        memberTypeSelect.addEventListener('change', function() {
            const parentFields = document.querySelectorAll('.parent-fields');
            const isPathfinder = this.value === 'pathfinder';
            
            parentFields.forEach(field => {
                if (isPathfinder) {
                    field.style.display = 'block';
                    field.querySelector('input').required = true;
                } else {
                    field.style.display = 'none';
                    field.querySelector('input').required = false;
                }
            });
        });
    }

    // Date validation
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(function(input) {
        input.addEventListener('change', function() {
            const selectedDate = new Date(this.value);
            const today = new Date();
            
            if (this.name === 'birth_date' && selectedDate > today) {
                alert('A data de nascimento não pode ser futura.');
                this.value = '';
            }
        });
    });

    console.log('Pathfinder Club Management System initialized successfully!');
});

// Utility functions
function formatDate(date) {
    return new Date(date).toLocaleDateString('pt-BR');
}

function calculateAge(birthDate) {
    const today = new Date();
    const birth = new Date(birthDate);
    let age = today.getFullYear() - birth.getFullYear();
    const monthDiff = today.getMonth() - birth.getMonth();
    
    if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
        age--;
    }
    
    return age;
}

function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

function validatePhone(phone) {
    const re = /^[\d\s\-\(\)\+]+$/;
    return re.test(phone) && phone.replace(/\D/g, '').length >= 10;
}

// Global error handler
window.addEventListener('error', function(event) {
    console.error('JavaScript error:', event.error);
});

// Service worker registration for offline capability (future enhancement)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        // Service worker registration would go here
        console.log('Service Worker support detected');
    });
}
