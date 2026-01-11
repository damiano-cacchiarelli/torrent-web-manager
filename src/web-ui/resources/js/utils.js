
function redirectToPage(url) {
    window.location.href = url;
}

function returnToPreviousPage() {
    window.history.back();
}

function loadComponent(relativePath) {
    return new Promise(function (resolve, reject) {
        $.ajax({
            url: relativePath,
            method: "GET",
            dataType: "html",
            success: function (response) {
                resolve(response);
            },
            error: function (xhr, status, error) {
                reject("Error loading component:", url, error);
            }
        })
    })
}
