from app.core.security import hash_password, verify_password


def test_argon2_password_hash_and_verify():
    password = "a-secure-test-password"
    hashed = hash_password(password)
    assert hashed.startswith("$argon2")
    assert verify_password(password, hashed)
    assert not verify_password("wrong-password", hashed)