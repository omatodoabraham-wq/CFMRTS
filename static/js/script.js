
document.addEventListener("DOMContentLoaded", function () {

    // Get the registration form
    const registerForm = document.getElementById("registerForm");

    if (registerForm) {

        registerForm.addEventListener("submit", function (event) {

            const password = registerForm.querySelector(
                'input[name="password"]'
            ).value;

            const confirmPassword = registerForm.querySelector(
                'input[name="confirm_password"]'
            ).value;

            // Check password length
            if (password.length < 8) {
                event.preventDefault();
                alert("Password must contain at least 8 characters.");
                return;
            }

            // Check if passwords match
            if (password !== confirmPassword) {
                event.preventDefault();
                alert("Passwords do not match!");
                return;
            }

            alert("Registration details validated successfully!");
        });

    }

});
