const API_URL = "/api/complaints";

// Mengambil dan menampilkan data pengaduan
async function loadComplaints() {
    const table = document.getElementById("complaintTable");

    try {
        const response = await fetch(API_URL);
        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Gagal mengambil data.");
        }

        const complaints = result.data;

        document.getElementById("totalComplaints").textContent = complaints.length;

        document.getElementById("waitingComplaints").textContent =
            complaints.filter(item => item.status === "Menunggu").length;

        document.getElementById("completedComplaints").textContent =
            complaints.filter(item => item.status === "Selesai").length;

        if (complaints.length === 0) {
            table.innerHTML = `
                <tr>
                    <td colspan="7" class="text-center text-muted">
                        Belum ada pengaduan.
                    </td>
                </tr>`;
            return;
        }

        table.innerHTML = complaints.map(item => `
            <tr>
                <td>${item.id}</td>
                <td>${escapeHTML(item.title)}</td>
                <td>${escapeHTML(item.category)}</td>
                <td>${escapeHTML(item.location)}</td>
                <td>${escapeHTML(item.priority)}</td>
                <td>
                    <select class="form-select form-select-sm"
                        onchange="updateStatus(${item.id}, this.value)">
                        <option value="Menunggu" ${item.status === "Menunggu" ? "selected" : ""}>Menunggu</option>
                        <option value="Diproses" ${item.status === "Diproses" ? "selected" : ""}>Diproses</option>
                        <option value="Selesai" ${item.status === "Selesai" ? "selected" : ""}>Selesai</option>
                    </select>
                </td>
                <td>
                    <div class="d-flex gap-1">
                        <button class="btn btn-sm btn-info text-white"
                            onclick="showDetail(${item.id})">
                            Detail
                        </button>

                        <button class="btn btn-sm btn-danger"
                            onclick="deleteComplaint(${item.id})">
                            Hapus
                        </button>
                    </div>
                </td>
            </tr>
        `).join("");

    } catch (error) {
        table.innerHTML = `
            <tr>
                <td colspan="7" class="text-center text-danger">
                    ${escapeHTML(error.message)}
                </td>
            </tr>`;
    }
}

// Mengamankan teks sebelum dimasukkan ke HTML
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

// Menambahkan pengaduan baru
document.getElementById("complaintForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const data = {
        reporter: document.getElementById("reporter").value,
        title: document.getElementById("title").value,
        category: document.getElementById("category").value,
        location: document.getElementById("location").value,
        description: document.getElementById("description").value,
        severity: document.getElementById("severity").value
    };

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Gagal mengirim pengaduan.");
        }

        alert("Pengaduan berhasil ditambahkan!");
        this.reset();
        loadComplaints();

    } catch (error) {
        alert(error.message);
    }
});

// Memperbarui status pengaduan
async function updateStatus(id, status) {
    try {
        const response = await fetch(`${API_URL}/${id}`, {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ status })
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Gagal memperbarui status.");
        }

        loadComplaints();

    } catch (error) {
        alert(error.message);
        loadComplaints();
    }
}

// Menghapus pengaduan
async function deleteComplaint(id) {
    if (!confirm("Apakah Anda yakin ingin menghapus pengaduan ini?")) {
        return;
    }

    try {
        const response = await fetch(`${API_URL}/${id}`, {
            method: "DELETE"
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Gagal menghapus pengaduan.");
        }

        alert("Pengaduan berhasil dihapus!");
        loadComplaints();

    } catch (error) {
        alert(error.message);
    }
}
    
// Menampilkan detail pengaduan
async function showDetail(id) {
    const modalElement = document.getElementById("detailModal");
    const modal = bootstrap.Modal.getOrCreateInstance(modalElement);
    const content = document.getElementById("detailContent");

    content.textContent = "Memuat data...";
    modal.show();

    try {
        const response = await fetch(`${API_URL}/${id}`);
        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Gagal mengambil detail.");
        }

        const item = result.data;

        content.innerHTML = `
            <table class="table">
                <tr><th>ID</th><td>${item.id}</td></tr>
                <tr><th>Pelapor</th><td>${escapeHTML(item.reporter)}</td></tr>
                <tr><th>Judul</th><td>${escapeHTML(item.title)}</td></tr>
                <tr><th>Kategori</th><td>${escapeHTML(item.category)}</td></tr>
                <tr><th>Lokasi</th><td>${escapeHTML(item.location)}</td></tr>
                <tr><th>Deskripsi</th><td>${escapeHTML(item.description)}</td></tr>
                <tr><th>Kerusakan</th><td>${escapeHTML(item.severity)}</td></tr>
                <tr><th>Prioritas</th><td>${escapeHTML(item.priority)}</td></tr>
                <tr><th>Status</th><td>${escapeHTML(item.status)}</td></tr>
                <tr><th>Dibuat</th><td>${escapeHTML(item.created_at)}</td></tr>
            </table>
        `;

    } catch (error) {
        content.textContent = error.message;
    }
}
// Memuat data ketika halaman pertama kali dibuka
loadComplaints();