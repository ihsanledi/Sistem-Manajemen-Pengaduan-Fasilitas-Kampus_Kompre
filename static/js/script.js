const API_URL = "/api/complaints";

let currentUser = null;

// Mengirim permintaan ke API
async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options
    });

    const result = await response.json();

    if (!response.ok || !result.success) {
        throw new Error(result.message || "Terjadi kesalahan.");
    }

    return result;
}

// Mengamankan teks sebelum dimasukkan ke HTML
function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

// Mengatur tampilan berdasarkan status login
function showDashboard(user) {
    currentUser = user;

    document.getElementById("authSection").classList.add("d-none");
    document.getElementById("dashboardSection").classList.remove("d-none");

    document.getElementById("userNavigation").classList.remove("d-none");
    document.getElementById("userNavigation").classList.add("d-flex");

    document.getElementById("userInfo").textContent =
        `${user.name} (${user.role})`;

    const isAdmin = user.role === "admin";
    const complaintForm = document.getElementById("complaintForm");

    const complaintFormContainer =
    complaintForm.closest(".content-card") ||
    complaintForm.closest(".card") ||
    complaintForm;

    complaintFormContainer.classList.toggle("d-none", isAdmin);
    document.getElementById("dashboardTitle").textContent =
        isAdmin ? "Dashboard Admin" : "Dashboard Mahasiswa";

    document.getElementById("dashboardDescription").textContent =
        isAdmin
            ? "Kelola dan pantau seluruh pengaduan fasilitas kampus."
            : "Buat dan pantau pengaduan fasilitas kampus milik Anda.";

    loadComplaints();
}

// Menampilkan halaman autentikasi
function showAuth() {
    currentUser = null;

    document.getElementById("authSection").classList.remove("d-none");
    document.getElementById("dashboardSection").classList.add("d-none");
    document.getElementById("userNavigation").classList.add("d-none");
}

// Memeriksa sesi pengguna
async function checkSession() {
    try {
        const result = await apiRequest("/api/me");
        showDashboard(result.data);
    } catch (error) {
        showAuth();
    }
}

// Berpindah ke form registrasi
document.getElementById("showRegister").addEventListener("click", () => {
    document.getElementById("loginCard").classList.add("d-none");
    document.getElementById("registerCard").classList.remove("d-none");
});

// Berpindah ke form login
document.getElementById("showLogin").addEventListener("click", () => {
    document.getElementById("registerCard").classList.add("d-none");
    document.getElementById("loginCard").classList.remove("d-none");
});

// Registrasi mahasiswa
document.getElementById("registerForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const data = {
        name: document.getElementById("registerName").value.trim(),
        email: document.getElementById("registerEmail").value.trim(),
        password: document.getElementById("registerPassword").value
    };

    try {
        const result = await apiRequest("/api/register", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        alert(result.message || "Registrasi berhasil.");

        document.getElementById("loginEmail").value = data.email;
        document.getElementById("loginPassword").value = "";

        this.reset();

        document.getElementById("registerCard").classList.add("d-none");
        document.getElementById("loginCard").classList.remove("d-none");

    } catch (error) {
        alert(error.message);
    }
});

// Login pengguna
document.getElementById("loginForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const data = {
        email: document.getElementById("loginEmail").value.trim(),
        password: document.getElementById("loginPassword").value
    };

    try {
        const result = await apiRequest("/api/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        this.reset();
        showDashboard(result.data);

    } catch (error) {
        alert(error.message);
    }
});

// Logout pengguna
document.getElementById("logoutButton").addEventListener("click", async () => {
    try {
        await apiRequest("/api/logout", {
            method: "POST"
        });

        showAuth();

        document.getElementById("loginCard").classList.remove("d-none");
        document.getElementById("registerCard").classList.add("d-none");

    } catch (error) {
        alert(error.message);
    }
});

// Mengambil dan menampilkan data pengaduan
async function loadComplaints() {
    const table = document.getElementById("complaintTable");

    try {
        const result = await apiRequest(API_URL);
        const complaints = result.data;
        const isAdmin = currentUser.role === "admin";

        document.getElementById("totalComplaints").textContent =
            complaints.length;

        document.getElementById("waitingComplaints").textContent =
            complaints.filter(item => item.status === "Menunggu").length;

        document.getElementById("completedComplaints").textContent =
            complaints.filter(item => item.status === "Selesai").length;

        if (complaints.length === 0) {
            table.innerHTML = `
                <tr>
                    <td colspan="8" class="text-center text-muted">
                        Belum ada pengaduan.
                    </td>
                </tr>`;
            return;
        }

        table.innerHTML = complaints.map(item => {

        const statusDisplay = isAdmin
        ? `
        <select class="form-select form-select-sm"
            onchange="updateStatus(${item.id}, this.value)">

            <option value="Menunggu"
                ${item.status === "Menunggu" ? "selected" : ""}>
                Menunggu
            </option>

            <option value="Diverifikasi"
                ${item.status === "Diverifikasi" ? "selected" : ""}>
                Diverifikasi
            </option>

            <option value="Ditolak"
                ${item.status === "Ditolak" ? "selected" : ""}>
                Ditolak
            </option>

            <option value="Diproses"
                ${item.status === "Diproses" ? "selected" : ""}>
                Diproses
            </option>

            <option value="Selesai"
                ${item.status === "Selesai" ? "selected" : ""}>
                Selesai
            </option>

        </select>`
        : `<span class="badge bg-secondary">
        ${escapeHTML(item.status)}
       </span>`;

            const deleteButton = !isAdmin
            ? `
                <button class="btn btn-sm btn-danger"
                    onclick="deleteComplaint(${item.id})">
                    Hapus
                </button>`
            : "";

            return `
                <tr>
                    <td>${item.id}</td>
                    <td>${escapeHTML(item.reporter)}</td>
                    <td>${escapeHTML(item.title)}</td>
                    <td>${escapeHTML(item.category)}</td>
                    <td>${escapeHTML(item.location)}</td>
                    <td>${escapeHTML(item.priority)}</td>
                    <td>${statusDisplay}</td>
                    <td>
                        <div class="d-flex gap-1">
                            <button class="btn btn-sm btn-info text-white"
                                onclick="showDetail(${item.id})">
                                Detail
                            </button>

                            ${deleteButton}
                        </div>
                    </td>
                </tr>
            `;
        }).join("");

    } catch (error) {
        table.innerHTML = `
            <tr>
                <td colspan="8" class="text-center text-danger">
                    ${escapeHTML(error.message)}
                </td>
            </tr>`;
    }
}

    // Menambahkan pengaduan baru
    document.getElementById("complaintForm").addEventListener("submit", async function(event) {
        event.preventDefault()
            if (!currentUser || currentUser.role !== "mahasiswa") {
            alert("Hanya mahasiswa yang dapat membuat pengaduan.");
            return;
        };

    const data = {
        title: document.getElementById("title").value.trim(),
        category: document.getElementById("category").value,
        location: document.getElementById("location").value.trim(),
        description: document.getElementById("description").value.trim(),
        severity: document.getElementById("severity").value
    };

    try {
        const result = await apiRequest(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        alert(result.message || "Pengaduan berhasil ditambahkan.");

        this.reset();
        loadComplaints();

    } catch (error) {
        alert(error.message);
    }
});

// Memperbarui status pengaduan khusus admin
async function updateStatus(id, status) {
    if (currentUser.role !== "admin") {
        alert("Anda tidak memiliki hak akses.");
        return;
    }

    try {
        const result = await apiRequest(`${API_URL}/${id}`, {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ status })
        });

        alert(result.message);
        loadComplaints();

    } catch (error) {
        alert(error.message);
        loadComplaints();
    }
}

// Menghapus pengaduan khusus mahasiswa
async function deleteComplaint(id) {
    if (currentUser.role !== "mahasiswa") {
        alert("Anda tidak memiliki hak akses.");
        return;
    }

    if (!confirm("Apakah Anda yakin ingin menghapus pengaduan ini?")) {
        return;
    }

    try {
        const result = await apiRequest(`${API_URL}/${id}`, {
            method: "DELETE"
        });

        alert(result.message || "Pengaduan berhasil dihapus.");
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
        const result = await apiRequest(`${API_URL}/${id}`);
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

// Memeriksa sesi ketika halaman pertama kali dibuka
checkSession();