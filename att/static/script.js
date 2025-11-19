// Update attendance and statistics every 2 seconds
function updateAttendance() {
    fetch('/api/attendance')
        .then(response => response.json())
        .then(data => {
            const attendanceList = document.getElementById('attendanceList');
            
            if (Object.keys(data).length === 0) {
                attendanceList.innerHTML = '<p class="empty-state">No attendance marked yet</p>';
            } else {
                attendanceList.innerHTML = Object.entries(data)
                    .sort((a, b) => b[1].time.localeCompare(a[1].time))
                    .map(([name, info]) => `
                        <div class="attendance-item">
                            <div class="name">${name}</div>
                            <div class="time">✓ ${info.time}</div>
                        </div>
                    `).join('');
            }
        });
    
    // Update statistics
    fetch('/api/statistics')
        .then(response => response.json())
        .then(data => {
            document.getElementById('presentCount').textContent = data.present_today;
            document.getElementById('totalCount').textContent = data.total_people;
            document.getElementById('absentCount').textContent = data.absent;
        });
}

function reloadFaces() {
    fetch('/api/reload-faces', { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            alert(data.message);
        });
}

// Update every 2 seconds
setInterval(updateAttendance, 2000);

// Initial update
updateAttendance();