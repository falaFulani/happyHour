// API Configuration
const API_BASE_URL = 'http://localhost:5000/api';

// Current state
let currentPage = {
    members: 1,
    villages: 1,
    rounds: 1,
    contributions: 1
};

// Debounce timers for search
let searchTimeout = null;
let roundSearchTimeout = null;

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    setupNavigation();
    setupModal();
    setupMemberFilters();
    loadVillagesForFilter();
    loadMembers();
    loadVillagesForRoundFilter();
    loadVillagesForContributionFilters();
    loadRoundsForContributionFilter();
    loadMembersForContributionFilter();
});

// Setup member filter event listeners
function setupMemberFilters() {
    const villageFilter = document.getElementById('member-village-filter');
    const statusFilter = document.getElementById('member-status-filter');
    
    if (villageFilter) {
        villageFilter.addEventListener('change', () => {
            loadMembers(1);
        });
    }
    
    if (statusFilter) {
        statusFilter.addEventListener('change', () => {
            loadMembers(1);
        });
    }
}

// Navigation
function setupNavigation() {
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const view = btn.dataset.view;
            switchView(view);
        });
    });
}

function switchView(viewName) {
    // Update nav buttons
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.view === viewName) {
            btn.classList.add('active');
        }
    });

    // Update views
    document.querySelectorAll('.view').forEach(view => {
        view.classList.remove('active');
    });
    document.getElementById(`${viewName}-view`).classList.add('active');

    // Load data for the view
    switch(viewName) {
        case 'members':
            loadVillagesForFilter();
            loadMembers();
            break;
        case 'villages':
            loadVillages();
            break;
        case 'rounds':
            loadVillagesForRoundFilter();
            loadRounds();
            break;
        case 'contributions':
            loadVillagesForContributionFilters();
            loadRoundsForContributionFilter();
            loadMembersForContributionFilter();
            loadContributions();
            break;
        case 'reports':
            loadVillagesForReportFilter();
            loadReports();
            break;
    }
}

// Modal
function setupModal() {
    const modal = document.getElementById('modal');
    const closeBtn = document.querySelector('.close');
    
    closeBtn.onclick = () => {
        modal.classList.remove('active');
    };
    
    window.onclick = (event) => {
        if (event.target === modal) {
            modal.classList.remove('active');
        }
    };
}

function showModal(content) {
    document.getElementById('modal-body').innerHTML = content;
    document.getElementById('modal').classList.add('active');
}

// API Helpers
async function apiCall(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Request failed');
        }
        
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        showError(error.message);
        throw error;
    }
}

function showError(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error';
    errorDiv.textContent = message;
    document.querySelector('.view.active').insertBefore(errorDiv, document.querySelector('.view.active').firstChild);
    setTimeout(() => errorDiv.remove(), 5000);
}

function showSuccess(message) {
    const successDiv = document.createElement('div');
    successDiv.className = 'success';
    successDiv.textContent = message;
    document.querySelector('.view.active').insertBefore(successDiv, document.querySelector('.view.active').firstChild);
    setTimeout(() => successDiv.remove(), 5000);
}

// Members
async function loadMembers(page = 1) {
    const searchQuery = document.getElementById('member-search')?.value.trim() || '';
    const villageFilter = document.getElementById('member-village-filter')?.value || '';
    const statusFilter = document.getElementById('member-status-filter')?.value || 'all';
    
    // Build query parameters
    const params = new URLSearchParams();
    params.append('page', page);
    params.append('per_page', 20);
    
    // Determine which endpoint to use
    // Use search endpoint if we have any filters (search, village, or status)
    const hasFilters = searchQuery || villageFilter || statusFilter !== 'all';
    const endpoint = hasFilters ? '/members/search' : '/members';
    
    if (hasFilters) {
        if (searchQuery) {
            params.append('q', searchQuery);
        }
        
        if (villageFilter) {
            params.append('village_id', villageFilter);
        }
        
        // Handle status filter
        if (statusFilter === 'active') {
            params.append('active_only', 'true');
        } else if (statusFilter === 'inactive') {
            // API doesn't have inactive_only, so get all and filter client-side
            params.append('active_only', 'false');
        } else {
            // statusFilter === 'all' - get all members
            params.append('active_only', 'false');
        }
    }
    
    try {
        const data = await apiCall(`${endpoint}?${params.toString()}`);
        let members = data.members || [];
        
        // Filter inactive members client-side if needed
        // (API doesn't support inactive_only directly)
        if (statusFilter === 'inactive') {
            members = members.filter(m => !m.active);
        }
        
        displayMembers(members);
        
        // For inactive filter, pagination might be inaccurate due to client-side filtering
        // Show pagination from API, but note it may not be perfect
        if (statusFilter === 'inactive') {
            // Adjust pagination info for client-side filtered results
            const filteredPagination = {
                ...data.pagination,
                // Note: This is approximate since we filtered client-side
            };
            displayPagination('members-pagination', filteredPagination, loadMembers);
        } else {
            displayPagination('members-pagination', data.pagination, loadMembers);
        }
        
        currentPage.members = page;
    } catch (error) {
        document.getElementById('members-list').innerHTML = '<div class="error">Failed to load members</div>';
    }
}

// Debounced search function
function debounceSearch() {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => {
        loadMembers(1);
    }, 500); // Wait 500ms after user stops typing
}

// Clear all member filters
function clearMemberFilters() {
    document.getElementById('member-search').value = '';
    document.getElementById('member-village-filter').value = '';
    document.getElementById('member-status-filter').value = 'all';
    loadMembers(1);
}

// Load villages for filter dropdown
async function loadVillagesForFilter() {
    try {
        const data = await apiCall('/villages?per_page=100');
        const villageSelect = document.getElementById('member-village-filter');
        if (villageSelect && data.villages) {
            // Keep the "All Villages" option and add villages
            villageSelect.innerHTML = '<option value="">All Villages</option>';
            data.villages.forEach(village => {
                const option = document.createElement('option');
                option.value = village.id;
                option.textContent = village.name;
                villageSelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load villages for filter:', error);
    }
}

// Load villages for report filter dropdown
async function loadVillagesForReportFilter() {
    try {
        const data = await apiCall('/villages?per_page=100');
        const villageSelect = document.getElementById('report-village-filter');
        if (villageSelect && data.villages) {
            // Keep the "All Villages" option and add villages
            villageSelect.innerHTML = '<option value="">All Villages</option>';
            data.villages.forEach(village => {
                const option = document.createElement('option');
                option.value = village.id;
                option.textContent = village.name;
                villageSelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load villages for report filter:', error);
    }
}

function displayMembers(members) {
    const list = document.getElementById('members-list');
    if (members.length === 0) {
        list.innerHTML = '<div class="loading">No members found matching your filters</div>';
        return;
    }

    // Build HTML with result count
    const resultCount = `<div style="margin-bottom: 15px; color: #555; font-size: 14px;">Showing ${members.length} member${members.length !== 1 ? 's' : ''}</div>`;
    
    const membersHTML = members.map(member => `
        <div class="card">
            <h3>${member.name} <span class="badge ${member.active ? 'active' : 'inactive'}">${member.active ? 'Active' : 'Inactive'}</span></h3>
            <p><strong>Village:</strong> ${member.village_name || member.village || 'N/A'}</p>
            <p><strong>ID:</strong> ${member.id}</p>
            <div style="margin-top: 10px;">
                <button onclick="viewMember(${member.id})">View Details</button>
                <button onclick="editMember(${member.id})">Edit</button>
                ${member.active ? 
                    `<button onclick="deactivateMember(${member.id})">Deactivate</button>` :
                    `<button onclick="activateMember(${member.id})">Activate</button>`
                }
            </div>
        </div>
    `).join('');
    
    list.innerHTML = resultCount + membersHTML;
}

// Villages
async function loadVillages(page = 1) {
    const searchQuery = document.getElementById('village-search')?.value || '';
    const searchParam = searchQuery ? `&q=${encodeURIComponent(searchQuery)}` : '';
    
    try {
        const data = await apiCall(`/villages?page=${page}&per_page=20${searchParam}`);
        displayVillages(data.villages || []);
        displayPagination('villages-pagination', data.pagination, loadVillages);
        currentPage.villages = page;
    } catch (error) {
        document.getElementById('villages-list').innerHTML = '<div class="error">Failed to load villages</div>';
    }
}

function displayVillages(villages) {
    const list = document.getElementById('villages-list');
    if (villages.length === 0) {
        list.innerHTML = '<div class="loading">No villages found</div>';
        return;
    }

    list.innerHTML = villages.map(village => `
        <div class="card">
            <h3>${village.name}</h3>
            <p><strong>Total Members:</strong> ${village.member_count || 0}</p>
            <p><strong>Active Members:</strong> ${village.active_member_count || 0}</p>
            <div style="margin-top: 10px;">
                <button onclick="viewVillage(${village.id})">View Details</button>
                <button onclick="editVillage(${village.id})">Edit</button>
            </div>
        </div>
    `).join('');
}

// Rounds
async function loadRounds(page = 1) {
    const searchQuery = document.getElementById('round-search')?.value.trim() || '';
    const villageFilter = document.getElementById('round-village-filter')?.value || '';
    const yearFilter = document.getElementById('round-year-filter')?.value || '';
    
    const params = new URLSearchParams();
    params.append('page', page);
    params.append('per_page', 20);
    
    if (searchQuery) {
        params.append('q', searchQuery);
    }
    if (villageFilter) {
        params.append('village_id', villageFilter);
    }
    if (yearFilter) {
        params.append('year', yearFilter);
    }
    
    try {
        const endpoint = searchQuery ? `/rounds/search?${params.toString()}` : `/rounds?${params.toString()}`;
        const data = await apiCall(endpoint);
        displayRounds(data.rounds || []);
        displayPagination('rounds-pagination', data.pagination, loadRounds);
        currentPage.rounds = page;
    } catch (error) {
        document.getElementById('rounds-list').innerHTML = '<div class="error">Failed to load rounds</div>';
    }
}

function displayRounds(rounds) {
    const list = document.getElementById('rounds-list');
    if (rounds.length === 0) {
        list.innerHTML = '<div class="loading">No rounds found</div>';
        return;
    }

    const resultCount = `<div style="margin-bottom: 15px; color: #555; font-size: 14px;">Showing ${rounds.length} round${rounds.length !== 1 ? 's' : ''}</div>`;
    
    list.innerHTML = resultCount + rounds.map(round => `
        <div class="card">
            <h3>${round.name} (${round.year})</h3>
            <p><strong>Village:</strong> ${round.village || 'N/A'}</p>
            <p><strong>Total Contributions:</strong> $${round.total_contributions.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</p>
            <p><strong>Contribution Count:</strong> ${round.contribution_count || 0}</p>
            <p><strong>Contributors:</strong> ${round.contributors || 0}</p>
            <div style="margin-top: 10px;">
                <button onclick="viewRound(${round.id})">View Details</button>
                <button onclick="editRound(${round.id})">Edit</button>
                <button onclick="viewRoundContributions(${round.id})">View Contributions</button>
            </div>
        </div>
    `).join('');
}

function debounceRoundSearch() {
    clearTimeout(roundSearchTimeout);
    roundSearchTimeout = setTimeout(() => {
        loadRounds(1);
    }, 500);
}

function clearRoundFilters() {
    document.getElementById('round-search').value = '';
    document.getElementById('round-village-filter').value = '';
    document.getElementById('round-year-filter').value = '';
    loadRounds(1);
}

async function loadVillagesForRoundFilter() {
    try {
        const data = await apiCall('/villages?per_page=100');
        const villageSelect = document.getElementById('round-village-filter');
        if (villageSelect && data.villages) {
            villageSelect.innerHTML = '<option value="">All Villages</option>';
            data.villages.forEach(village => {
                const option = document.createElement('option');
                option.value = village.id;
                option.textContent = village.name;
                villageSelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load villages for round filter:', error);
    }
}

// Contributions
async function loadContributions(page = 1) {
    const personFilter = document.getElementById('contribution-person-filter')?.value || '';
    const roundFilter = document.getElementById('contribution-round-filter')?.value || '';
    const villageFilter = document.getElementById('contribution-village-filter')?.value || '';
    const yearFilter = document.getElementById('contribution-year-filter')?.value || '';
    const minAmount = document.getElementById('contribution-min-amount')?.value || '';
    const maxAmount = document.getElementById('contribution-max-amount')?.value || '';
    
    const params = new URLSearchParams();
    params.append('page', page);
    params.append('per_page', 20);
    
    if (personFilter) params.append('person_id', personFilter);
    if (roundFilter) params.append('round_id', roundFilter);
    if (villageFilter) params.append('village_id', villageFilter);
    if (yearFilter) params.append('year', yearFilter);
    if (minAmount) params.append('min_amount', minAmount);
    if (maxAmount) params.append('max_amount', maxAmount);
    
    try {
        const data = await apiCall(`/contributions?${params.toString()}`);
        displayContributions(data.contributions || []);
        displayPagination('contributions-pagination', data.pagination, loadContributions);
        currentPage.contributions = page;
    } catch (error) {
        document.getElementById('contributions-list').innerHTML = '<div class="error">Failed to load contributions</div>';
    }
}

function displayContributions(contributions) {
    const list = document.getElementById('contributions-list');
    if (contributions.length === 0) {
        list.innerHTML = '<div class="loading">No contributions found matching your filters</div>';
        return;
    }

    const resultCount = `<div style="margin-bottom: 15px; color: #555; font-size: 14px;">Showing ${contributions.length} contribution${contributions.length !== 1 ? 's' : ''}</div>`;
    
    list.innerHTML = resultCount + contributions.map(contrib => `
        <div class="card">
            <h3>$${contrib.amount.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</h3>
            <p><strong>Member:</strong> ${contrib.person_name || 'N/A'}</p>
            <p><strong>Village:</strong> ${contrib.village || 'N/A'}</p>
            <p><strong>Round:</strong> ${contrib.round_name || 'N/A'} (${contrib.round_year || 'N/A'})</p>
            <p><strong>Date:</strong> ${contrib.date ? new Date(contrib.date).toLocaleDateString() : 'N/A'}</p>
            <div style="margin-top: 10px;">
                <button onclick="viewContribution(${contrib.id})">View Details</button>
                <button onclick="editContribution(${contrib.id})">Edit</button>
                <button onclick="deleteContribution(${contrib.id})">Delete</button>
            </div>
        </div>
    `).join('');
}

function clearContributionFilters() {
    document.getElementById('contribution-person-filter').value = '';
    document.getElementById('contribution-round-filter').value = '';
    document.getElementById('contribution-village-filter').value = '';
    document.getElementById('contribution-year-filter').value = '';
    document.getElementById('contribution-min-amount').value = '';
    document.getElementById('contribution-max-amount').value = '';
    loadContributions(1);
}

async function loadVillagesForContributionFilters() {
    try {
        const data = await apiCall('/villages?per_page=100');
        const villageSelect = document.getElementById('contribution-village-filter');
        if (villageSelect && data.villages) {
            villageSelect.innerHTML = '<option value="">All Villages</option>';
            data.villages.forEach(village => {
                const option = document.createElement('option');
                option.value = village.id;
                option.textContent = village.name;
                villageSelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load villages for contribution filter:', error);
    }
}

async function loadRoundsForContributionFilter() {
    try {
        const data = await apiCall('/rounds?per_page=100');
        const roundSelect = document.getElementById('contribution-round-filter');
        if (roundSelect && data.rounds) {
            roundSelect.innerHTML = '<option value="">All Rounds</option>';
            data.rounds.forEach(round => {
                const option = document.createElement('option');
                option.value = round.id;
                option.textContent = `${round.name} (${round.year})`;
                roundSelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load rounds for contribution filter:', error);
    }
}

async function loadMembersForContributionFilter() {
    try {
        const data = await apiCall('/members?per_page=100');
        const personSelect = document.getElementById('contribution-person-filter');
        if (personSelect && data.members) {
            personSelect.innerHTML = '<option value="">All Members</option>';
            data.members.forEach(member => {
                const option = document.createElement('option');
                option.value = member.id;
                option.textContent = member.name;
                personSelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Failed to load members for contribution filter:', error);
    }
}

// Reports
async function loadReports() {
    const villageFilter = document.getElementById('report-village-filter')?.value || '';
    
    try {
        // Load all reports in parallel
        const [villagesReport, membersReport, topMembers, topVillages] = await Promise.all([
            apiCall('/villages/report'),
            apiCall('/members/report' + (villageFilter ? `?village_id=${villageFilter}` : '')),
            apiCall('/members/top-contributors?limit=10' + (villageFilter ? `&village_id=${villageFilter}` : '')),
            apiCall('/villages/top-contributing?limit=10')
        ]);
        
        displaySummaryCards(villagesReport, membersReport);
        displayTopMembers(topMembers.top_contributors || []);
        displayTopVillages(topVillages.top_villages || []);
        displayVillageReport(villagesReport.report || []);
        displayMemberReport(membersReport.report || []);
    } catch (error) {
        console.error('Failed to load reports:', error);
        showError('Failed to load reports. Please try again.');
    }
}

function displaySummaryCards(villagesReport, membersReport) {
    const cardsContainer = document.getElementById('summary-cards');
    
    // Calculate totals
    const totalVillages = villagesReport.total_villages || 0;
    const totalMembers = membersReport.total_members || 0;
    const totalContributions = (villagesReport.report || []).reduce((sum, v) => sum + (v.total_contributions || 0), 0);
    const totalContributionsCount = (villagesReport.report || []).reduce((sum, v) => sum + (v.contribution_count || 0), 0);
    const activeMembers = (membersReport.report || []).filter(m => m.active).length;
    const inactiveMembers = totalMembers - activeMembers;
    
    cardsContainer.innerHTML = `
        <div class="summary-card">
            <div class="card-icon">🏘️</div>
            <div class="card-content">
                <div class="card-value">${totalVillages}</div>
                <div class="card-label">Total Villages</div>
            </div>
        </div>
        <div class="summary-card">
            <div class="card-icon">👥</div>
            <div class="card-content">
                <div class="card-value">${totalMembers}</div>
                <div class="card-label">Total Members</div>
                <div class="card-subtext">${activeMembers} active, ${inactiveMembers} inactive</div>
            </div>
        </div>
        <div class="summary-card">
            <div class="card-icon">💰</div>
            <div class="card-content">
                <div class="card-value">$${totalContributions.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</div>
                <div class="card-label">Total Contributions</div>
                <div class="card-subtext">${totalContributionsCount} transactions</div>
            </div>
        </div>
        <div class="summary-card">
            <div class="card-icon">📊</div>
            <div class="card-content">
                <div class="card-value">$${(totalContributions / totalMembers || 0).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</div>
                <div class="card-label">Average per Member</div>
            </div>
        </div>
    `;
}

function displayTopMembers(members) {
    const container = document.getElementById('top-members');
    if (members.length === 0) {
        container.innerHTML = '<div class="loading">No data available</div>';
        return;
    }
    
    container.innerHTML = `
        <table class="report-table">
            <thead>
                <tr>
                    <th>Rank</th>
                    <th>Name</th>
                    <th>Village</th>
                    <th>Total Contributions</th>
                    <th>Count</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                ${members.map(member => `
                    <tr>
                        <td><strong>#${member.rank}</strong></td>
                        <td>${member.name}</td>
                        <td>${member.village || 'N/A'}</td>
                        <td><strong>$${member.total_contributions.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</strong></td>
                        <td>${member.contribution_count || 0}</td>
                        <td><span class="badge ${member.active ? 'active' : 'inactive'}">${member.active ? 'Active' : 'Inactive'}</span></td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

function displayTopVillages(villages) {
    const container = document.getElementById('top-villages');
    if (villages.length === 0) {
        container.innerHTML = '<div class="loading">No data available</div>';
        return;
    }
    
    container.innerHTML = `
        <table class="report-table">
            <thead>
                <tr>
                    <th>Rank</th>
                    <th>Village Name</th>
                    <th>Total Contributions</th>
                    <th>Contribution Count</th>
                    <th>Contributing Members</th>
                </tr>
            </thead>
            <tbody>
                ${villages.map(village => `
                    <tr>
                        <td><strong>#${village.rank}</strong></td>
                        <td>${village.name}</td>
                        <td><strong>$${village.total_contributions.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</strong></td>
                        <td>${village.contribution_count || 0}</td>
                        <td>${village.contributing_members || 0}</td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

function displayVillageReport(villages) {
    const container = document.getElementById('village-report');
    if (villages.length === 0) {
        container.innerHTML = '<div class="loading">No data available</div>';
        return;
    }
    
    container.innerHTML = `
        <table class="report-table">
            <thead>
                <tr>
                    <th>Village Name</th>
                    <th>Total Members</th>
                    <th>Active</th>
                    <th>Inactive</th>
                    <th>Total Contributions</th>
                    <th>Count</th>
                    <th>Avg per Member</th>
                </tr>
            </thead>
            <tbody>
                ${villages.map(village => `
                    <tr>
                        <td><strong>${village.name}</strong></td>
                        <td>${village.total_members || 0}</td>
                        <td>${village.active_members || 0}</td>
                        <td>${village.inactive_members || 0}</td>
                        <td><strong>$${village.total_contributions.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</strong></td>
                        <td>${village.contribution_count || 0}</td>
                        <td>$${village.average_per_member.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

function displayMemberReport(members) {
    const container = document.getElementById('member-report');
    if (members.length === 0) {
        container.innerHTML = '<div class="loading">No data available</div>';
        return;
    }
    
    // Limit to top 50 for display
    const displayMembers = members.slice(0, 50);
    
    container.innerHTML = `
        <div style="margin-bottom: 10px; color: #555;">
            Showing top ${displayMembers.length} of ${members.length} members
        </div>
        <table class="report-table">
            <thead>
                <tr>
                    <th>Name</th>
                    <th>Village</th>
                    <th>Total Contributions</th>
                    <th>Count</th>
                    <th>Average</th>
                    <th>Last Contribution</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                ${displayMembers.map(member => `
                    <tr>
                        <td><strong>${member.name}</strong></td>
                        <td>${member.village || 'N/A'}</td>
                        <td><strong>$${member.total_contributions.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</strong></td>
                        <td>${member.contribution_count || 0}</td>
                        <td>$${member.average_contribution.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</td>
                        <td>${member.last_contribution_date ? new Date(member.last_contribution_date).toLocaleDateString() : 'Never'}</td>
                        <td><span class="badge ${member.active ? 'active' : 'inactive'}">${member.active ? 'Active' : 'Inactive'}</span></td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

// Pagination
function displayPagination(elementId, pagination, callback) {
    const paginationDiv = document.getElementById(elementId);
    if (!pagination || pagination.pages <= 1) {
        paginationDiv.innerHTML = '';
        return;
    }

    paginationDiv.innerHTML = `
        <button ${!pagination.has_prev ? 'disabled' : ''} onclick="${callback.name}(${pagination.page - 1})">Previous</button>
        <span>Page ${pagination.page} of ${pagination.pages}</span>
        <button ${!pagination.has_next ? 'disabled' : ''} onclick="${callback.name}(${pagination.page + 1})">Next</button>
    `;
}

// Forms
function showAddMemberForm() {
    loadVillagesForSelect().then(villages => {
        const form = `
            <h2>Add New Member</h2>
            <form onsubmit="addMember(event)">
                <div class="form-group">
                    <label>Name:</label>
                    <input type="text" name="name" required />
                </div>
                <div class="form-group">
                    <label>Village:</label>
                    <select name="village_id" required>
                        <option value="">Select a village</option>
                        ${villages.map(v => `<option value="${v.id}">${v.name}</option>`).join('')}
                    </select>
                </div>
                <div class="form-group">
                    <label>
                        <input type="checkbox" name="active" checked />
                        Active
                    </label>
                </div>
                <div class="form-actions">
                    <button type="submit" class="btn-primary">Add Member</button>
                    <button type="button" class="btn-secondary" onclick="document.getElementById('modal').classList.remove('active')">Cancel</button>
                </div>
            </form>
        `;
        showModal(form);
    });
}

async function addMember(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = {
        name: formData.get('name'),
        village_id: parseInt(formData.get('village_id')),
        active: formData.get('active') === 'on'
    };

    try {
        await apiCall('/members', {
            method: 'POST',
            body: JSON.stringify(data)
        });
        showSuccess('Member added successfully');
        document.getElementById('modal').classList.remove('active');
        loadMembers();
    } catch (error) {
        showError('Failed to add member');
    }
}

function showAddVillageForm() {
    const form = `
        <h2>Add New Village</h2>
        <form onsubmit="addVillage(event)">
            <div class="form-group">
                <label>Name:</label>
                <input type="text" name="name" required />
            </div>
            <div class="form-actions">
                <button type="submit" class="btn-primary">Add Village</button>
                <button type="button" class="btn-secondary" onclick="document.getElementById('modal').classList.remove('active')">Cancel</button>
            </div>
        </form>
    `;
    showModal(form);
}

async function addVillage(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = {
        name: formData.get('name')
    };

    try {
        await apiCall('/villages', {
            method: 'POST',
            body: JSON.stringify(data)
        });
        showSuccess('Village added successfully');
        document.getElementById('modal').classList.remove('active');
        loadVillages();
    } catch (error) {
        showError('Failed to add village');
    }
}

async function loadVillagesForSelect() {
    try {
        const data = await apiCall('/villages?per_page=100');
        return data.villages || [];
    } catch (error) {
        return [];
    }
}

// Member actions
async function viewMember(id) {
    try {
        const member = await apiCall(`/members/${id}`);
        const stats = await apiCall(`/members/${id}/stats`);
        const form = `
            <h2>Member Details</h2>
            <p><strong>Name:</strong> ${member.name}</p>
            <p><strong>Village:</strong> ${member.village_name || 'N/A'}</p>
            <p><strong>Status:</strong> ${member.active ? 'Active' : 'Inactive'}</p>
            ${stats.statistics ? `
                <h3>Statistics</h3>
                <p><strong>Total Contributions:</strong> $${stats.statistics.total_contributions}</p>
                <p><strong>Contribution Count:</strong> ${stats.statistics.contribution_count}</p>
                <p><strong>Average:</strong> $${stats.statistics.average_contribution}</p>
            ` : ''}
            <div class="form-actions">
                <button class="btn-secondary" onclick="document.getElementById('modal').classList.remove('active')">Close</button>
            </div>
        `;
        showModal(form);
    } catch (error) {
        showError('Failed to load member details');
    }
}

async function activateMember(id) {
    try {
        await apiCall(`/members/${id}/activate`, { method: 'POST' });
        showSuccess('Member activated');
        loadMembers();
    } catch (error) {
        showError('Failed to activate member');
    }
}

async function deactivateMember(id) {
    if (!confirm('Are you sure you want to deactivate this member?')) return;
    
    try {
        await apiCall(`/members/${id}`, { method: 'DELETE' });
        showSuccess('Member deactivated');
        loadMembers();
    } catch (error) {
        showError('Failed to deactivate member');
    }
}

function editMember(id) {
    // Implement edit functionality
    showError('Edit functionality coming soon');
}

function viewVillage(id) {
    // Implement village view
    showError('Village details coming soon');
}

function editVillage(id) {
    // Implement village edit
    showError('Edit functionality coming soon');
}

// Round functions
async function viewRound(id) {
    try {
        const round = await apiCall(`/rounds/${id}`);
        const form = `
            <h2>Round Details</h2>
            <p><strong>Name:</strong> ${round.name}</p>
            <p><strong>Year:</strong> ${round.year}</p>
            <p><strong>Village:</strong> ${round.village || 'N/A'}</p>
            <h3>Statistics</h3>
            <p><strong>Total Contributions:</strong> $${round.statistics.total_contributions.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</p>
            <p><strong>Contribution Count:</strong> ${round.statistics.contribution_count}</p>
            <p><strong>Average:</strong> $${round.statistics.average_contribution.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</p>
            <p><strong>Unique Contributors:</strong> ${round.statistics.unique_contributors}</p>
            ${round.top_contributors && round.top_contributors.length > 0 ? `
                <h3>Top Contributors</h3>
                <ul>
                    ${round.top_contributors.map(c => `<li>${c.name}: $${c.total.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</li>`).join('')}
                </ul>
            ` : ''}
            <div class="form-actions">
                <button class="btn-secondary" onclick="document.getElementById('modal').classList.remove('active')">Close</button>
            </div>
        `;
        showModal(form);
    } catch (error) {
        showError('Failed to load round details');
    }
}

function viewRoundContributions(id) {
    window.location.hash = 'contributions';
    document.getElementById('contribution-round-filter').value = id;
    switchView('contributions');
    loadContributions();
}

function editRound(id) {
    showError('Edit round functionality coming soon');
}

function showAddRoundForm() {
    loadVillagesForSelect().then(villages => {
        const currentYear = new Date().getFullYear();
        const form = `
            <h2>Add New Round</h2>
            <form onsubmit="addRound(event)">
                <div class="form-group">
                    <label>Name:</label>
                    <input type="text" name="name" required />
                </div>
                <div class="form-group">
                    <label>Year:</label>
                    <input type="number" name="year" value="${currentYear}" min="1900" max="2100" required />
                </div>
                <div class="form-group">
                    <label>Village:</label>
                    <select name="village_id" required>
                        <option value="">Select a village</option>
                        ${villages.map(v => `<option value="${v.id}">${v.name}</option>`).join('')}
                    </select>
                </div>
                <div class="form-actions">
                    <button type="submit" class="btn-primary">Add Round</button>
                    <button type="button" class="btn-secondary" onclick="document.getElementById('modal').classList.remove('active')">Cancel</button>
                </div>
            </form>
        `;
        showModal(form);
    });
}

async function addRound(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = {
        name: formData.get('name'),
        year: parseInt(formData.get('year')),
        village_id: parseInt(formData.get('village_id'))
    };

    try {
        await apiCall('/rounds', {
            method: 'POST',
            body: JSON.stringify(data)
        });
        showSuccess('Round added successfully');
        document.getElementById('modal').classList.remove('active');
        loadRounds();
    } catch (error) {
        showError('Failed to add round');
    }
}

// Contribution functions
async function viewContribution(id) {
    try {
        const contrib = await apiCall(`/contributions/${id}`);
        const form = `
            <h2>Contribution Details</h2>
            <p><strong>Amount:</strong> $${contrib.amount.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}</p>
            <p><strong>Date:</strong> ${contrib.date ? new Date(contrib.date).toLocaleDateString() : 'N/A'}</p>
            <h3>Member</h3>
            <p><strong>Name:</strong> ${contrib.person.name}</p>
            <p><strong>Village:</strong> ${contrib.person.village || 'N/A'}</p>
            <p><strong>Status:</strong> ${contrib.person.active ? 'Active' : 'Inactive'}</p>
            <h3>Round</h3>
            <p><strong>Name:</strong> ${contrib.round.name}</p>
            <p><strong>Year:</strong> ${contrib.round.year}</p>
            <div class="form-actions">
                <button class="btn-secondary" onclick="document.getElementById('modal').classList.remove('active')">Close</button>
            </div>
        `;
        showModal(form);
    } catch (error) {
        showError('Failed to load contribution details');
    }
}

function editContribution(id) {
    showError('Edit contribution functionality coming soon');
}

async function deleteContribution(id) {
    if (!confirm('Are you sure you want to delete this contribution?')) return;
    
    try {
        await apiCall(`/contributions/${id}`, { method: 'DELETE' });
        showSuccess('Contribution deleted');
        loadContributions();
    } catch (error) {
        showError('Failed to delete contribution');
    }
}

function showAddContributionForm() {
    Promise.all([
        loadVillagesForSelect(),
        loadRoundsForSelect(),
        loadMembersForSelect()
    ]).then(([villages, rounds, members]) => {
        const form = `
            <h2>Add New Contribution</h2>
            <form onsubmit="addContribution(event)">
                <div class="form-group">
                    <label>Amount:</label>
                    <input type="number" name="amount" step="0.01" min="0.01" required />
                </div>
                <div class="form-group">
                    <label>Member:</label>
                    <select name="person_id" required>
                        <option value="">Select a member</option>
                        ${members.map(m => `<option value="${m.id}">${m.name}${m.village_name ? ` (${m.village_name})` : ''}</option>`).join('')}
                    </select>
                </div>
                <div class="form-group">
                    <label>Round:</label>
                    <select name="round_id" required>
                        <option value="">Select a round</option>
                        ${rounds.map(r => `<option value="${r.id}">${r.name} (${r.year})</option>`).join('')}
                    </select>
                </div>
                <div class="form-group">
                    <label>Date (optional):</label>
                    <input type="date" name="date" />
                </div>
                <div class="form-actions">
                    <button type="submit" class="btn-primary">Add Contribution</button>
                    <button type="button" class="btn-secondary" onclick="document.getElementById('modal').classList.remove('active')">Cancel</button>
                </div>
            </form>
        `;
        showModal(form);
    });
}

function showBulkContributionForm() {
    Promise.all([
        loadVillagesForSelect(),
        loadRoundsForSelect(),
        loadMembersForSelect()
    ]).then(([villages, rounds, members]) => {
        const form = `
            <h2>Bulk Add Contributions</h2>
            <p style="color: #555; margin-bottom: 15px;">Add multiple contributions at once. Each line should be: amount,person_id,round_id,date(optional)</p>
            <form onsubmit="addBulkContributions(event)">
                <div class="form-group">
                    <label>Contributions (one per line):</label>
                    <textarea name="contributions" rows="10" placeholder="100.50,1,1,2024-01-15&#10;200.00,2,1,2024-01-16" required></textarea>
                    <small style="color: #777;">Format: amount,person_id,round_id,date(optional)</small>
                </div>
                <div class="form-actions">
                    <button type="submit" class="btn-primary">Add Contributions</button>
                    <button type="button" class="btn-secondary" onclick="document.getElementById('modal').classList.remove('active')">Cancel</button>
                </div>
            </form>
        `;
        showModal(form);
    });
}

async function addContribution(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = {
        amount: parseFloat(formData.get('amount')),
        person_id: parseInt(formData.get('person_id')),
        round_id: parseInt(formData.get('round_id'))
    };
    
    const date = formData.get('date');
    if (date) {
        data.date = date;
    }

    try {
        await apiCall('/contributions', {
            method: 'POST',
            body: JSON.stringify(data)
        });
        showSuccess('Contribution added successfully');
        document.getElementById('modal').classList.remove('active');
        loadContributions();
    } catch (error) {
        showError('Failed to add contribution');
    }
}

async function addBulkContributions(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const lines = formData.get('contributions').split('\n').filter(l => l.trim());
    
    const contributions = [];
    for (const line of lines) {
        const parts = line.split(',').map(p => p.trim());
        if (parts.length >= 3) {
            const contrib = {
                amount: parseFloat(parts[0]),
                person_id: parseInt(parts[1]),
                round_id: parseInt(parts[2])
            };
            if (parts[3]) {
                contrib.date = parts[3];
            }
            contributions.push(contrib);
        }
    }

    try {
        const result = await apiCall('/contributions/bulk', {
            method: 'POST',
            body: JSON.stringify({ contributions })
        });
        showSuccess(`Successfully created ${result.created_count} contributions${result.error_count > 0 ? ` (${result.error_count} errors)` : ''}`);
        document.getElementById('modal').classList.remove('active');
        loadContributions();
    } catch (error) {
        showError('Failed to add contributions');
    }
}

async function loadRoundsForSelect() {
    try {
        const data = await apiCall('/rounds?per_page=100');
        return data.rounds || [];
    } catch (error) {
        return [];
    }
}

async function loadMembersForSelect() {
    try {
        const data = await apiCall('/members?per_page=100');
        return data.members || [];
    } catch (error) {
        return [];
    }
}

