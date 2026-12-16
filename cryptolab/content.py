"""Theory text shown on the "Theory & weaknesses" tab of each page.

Kept in one place so the explanations can be reviewed and reused in the report.
Lines starting with '## ' are rendered as headings by the GUI.
"""

THEORY = {}

THEORY["home"] = """\
## What this application does
CryptoLab lets you try classical and modern cryptographic algorithms and see every
intermediate result: keys, ciphertext, recovered plaintext, hashes and verification
results - including the cases that are SUPPOSED to fail (wrong key, tampered data,
expired one-time password).

## Course stages covered
Stage 1  Caesar, Monoalphabetic, Playfair, DES
Stage 2  Columnar Transposition, AES-GCM
Stage 3  RSA (manual example + RSA-OAEP) and hybrid encryption
Stage 4  SHA-256, HMAC, HOTP / TOTP
Stage 5  Testing (pytest suite + built-in self-test) and integration in one app

## Four families of techniques
Symmetric encryption   one shared secret key encrypts and decrypts (Caesar ... AES).
Asymmetric encryption  public key encrypts, private key decrypts (RSA).
Hashing                one-way fingerprint of data, no key, cannot be reversed (SHA-256).
Authentication         proves who sent data and that it is unchanged (HMAC, GCM tag, OTP).

## Security rules followed
* Modern algorithms use established libraries (pycryptodome, hashlib/hmac, pyotp).
* Keys, IVs and nonces come from the operating system's secure random generator.
* A fresh AES-GCM nonce is generated for every encryption; a guard refuses reuse.
* No real keys, passwords or OTP secrets are stored in the code - test data only.
* Classical ciphers and DES are for learning only. This is NOT a production system.
"""

THEORY["caesar"] = """\
## How it works
Every letter is shifted by the same number k (the key) along the alphabet:
    C = (P + k) mod 26          P = (C - k) mod 26
Example with k = 3:  HELLO -> KHOOR

## Text normalisation / padding
No padding is needed. Upper and lower case are kept; spaces, digits and punctuation
are copied unchanged. Any integer key is accepted and reduced mod 26 (so 29 = 3).

## Weaknesses
* Only 25 useful keys: an attacker tries them all in microseconds
  (use the "Brute-force attack" button).
* Letter frequencies are preserved, so the most common ciphertext letter is
  usually E shifted by k.
* Word lengths, spaces and punctuation are visible.
"""

THEORY["mono"] = """\
## How it works
The key is any rearrangement (permutation) of the 26 letters. Each plaintext
letter is replaced by the key letter at the same position:
    ABCDEFGHIJKLMNOPQRSTUVWXYZ
    QWERTYUIOPASDFGHJKLZXCVBNM      A->Q, B->W, C->E ...
A key can be random or built from a keyword (keyword letters first, no repeats,
then the remaining letters of the alphabet).

## Text normalisation / padding
No padding. Case is preserved, non-letters are copied unchanged.

## Weaknesses
* The key space is huge (26! ~ 4 x 10^26), so brute force is impossible, BUT
* every plaintext letter always maps to the same ciphertext letter, so the
  letter frequencies of English (E, T, A, O, I, N ...) survive. Frequency
  analysis plus common words (THE, AND) breaks it by hand.
  Use the "Frequency analysis" button to see this.
* Word boundaries and repeated patterns are visible.
"""

THEORY["playfair"] = """\
## How it works
1. Build a 5x5 matrix from the keyword (duplicates removed) followed by the
   rest of the alphabet. I and J share a cell.
2. Split the message into pairs of letters (digraphs).
3. For each pair:
   * same row     -> replace each letter by the one to its RIGHT (wrap around)
   * same column  -> replace each letter by the one BELOW it (wrap around)
   * otherwise    -> the two letters form a rectangle; take the letter in the
                     same row at the other corner
   Decryption uses LEFT and UP instead.

## Text normalisation and padding
* Upper-case, remove everything except A-Z, replace J by I.
* A pair may not contain the same letter twice: BALLOON -> BA LX LO ON.
  The filler is X (Q is used when the doubled letter is X itself).
* If the length is odd the last letter is padded with X.
* After decryption the fillers are still there (HIDETHEGOLD...TREXESTUMP).
  The app shows a "best guess" with fillers removed, but this cannot be exact:
  a real X in the message looks the same as a filler.

## Weaknesses
* Still a substitution cipher, just on pairs: only 600 possible digraphs,
  so digraph-frequency analysis (TH, HE, IN, ER ...) breaks it.
* A pair and its reverse encrypt to reversed results (AB->XY means BA->YX).
* A letter never encrypts to itself and doubled letters never appear in a pair,
  which helps an attacker.
"""

THEORY["transposition"] = """\
## How it works (columnar transposition)
The letters are not changed - only their ORDER.
1. Write the message row by row under the key, one column per key character.
2. Number the columns by the alphabetical order of the key characters
   (equal characters left to right).
3. Read the columns in that order to get the ciphertext.
Key ZEBRAS gives order 6 3 2 4 1 5:
    Z E B R A S
    W E A R E D
    I S C O V E
    R E D X X X        ->  EVX ACD ESE ROX DEX WIR

## Text normalisation and padding
* Upper-case, keep letters A-Z only.
* The last row is padded with X so the grid is a full rectangle. This makes
  decryption simple (every column has the same length). The padding X's are
  visible at the end after decryption.

## Weaknesses
* Letter frequencies are exactly those of English, which tells the attacker it
  is a transposition and not a substitution.
* Anagramming: the attacker tries column widths and rearranges columns until
  common pairs (TH, HE, AN) appear. Known plaintext reveals the key quickly.
* A single transposition is weak; historically it was applied twice or combined
  with substitution - which is exactly what modern ciphers do in many rounds.
"""

THEORY["des"] = """\
## DES in short
* Block cipher: 64-bit block, 64-bit key of which 56 bits are effective
  (every 8th bit is parity). 16 rounds. Standardised in 1977.
* Feistel structure: the block is split into halves L and R. In each round
      L(i) = R(i-1)
      R(i) = L(i-1) XOR f(R(i-1), K(i))
  The same structure decrypts when the round keys are used in reverse order,
  so f itself never has to be inverted.

## One round of f(R, K)
1. Expansion E      32 -> 48 bits (some bits are repeated) to match the round key.
2. XOR              with the 48-bit round key K(i).
3. Substitution     eight S-boxes, each 6 bits -> 4 bits. The ONLY non-linear
                    step: it gives confusion.
4. Permutation P    shuffles the 32 bits so every S-box output feeds several
                    S-boxes next round: it gives diffusion.
Key schedule: PC-1 (64 -> 56 bits), split C/D, rotate left 1 or 2 bits per round,
PC-2 (56 -> 48 bits) gives K1 ... K16.

## How this app uses DES
* "DES" page: messages are encrypted with pycryptodome in CBC mode with a fresh
  random IV and PKCS#7 padding (1-8 bytes of value n are added so the length is
  a multiple of 8).
* "DES rounds" page: the course-style step-by-step implementation of one block
  shows every round. It is cross-checked against the library.

## Why DES is no longer secure
* 2^56 keys is too small: the EFF "Deep Crack" machine found a key in 56 hours
  (1998); today cloud GPUs or FPGAs do it in about a day or less.
* 64-bit blocks: after about 2^32 blocks (32 GB) collisions appear (Sweet32 attack).
* Withdrawn as a standard by NIST in 2005. 3DES is also deprecated. Use AES.
"""

THEORY["aes"] = """\
## AES (Rijndael)
* Block size: 128 bits, arranged as a 4x4 matrix of bytes called the state.
* Key size: 128, 192 or 256 bits -> 10, 12 or 14 rounds.
* Not a Feistel cipher: a substitution-permutation network that transforms the
  whole block in every round.

## Round operations
SubBytes     every byte is replaced through the S-box (non-linear, based on
             inversion in GF(2^8)) -> confusion.
ShiftRows    row r of the state is rotated left by r bytes -> spreads bytes
             across columns.
MixColumns   each column is multiplied by a fixed matrix in GF(2^8), so every
             output byte depends on all four input bytes -> diffusion.
             (Skipped in the final round.)
AddRoundKey  the state is XORed with the round key from the key schedule.
Start: AddRoundKey. Then rounds of Sub/Shift/Mix/Add. Last round without MixColumns.

## GCM mode (what the app uses)
* Galois/Counter Mode: counter mode turns AES into a stream cipher, and GHASH
  computes a 16-byte authentication tag over the ciphertext and optional
  Associated Data (AAD - visible but protected, e.g. a header).
* Decryption checks the tag first. Wrong key, changed ciphertext, changed tag or
  changed AAD -> "MAC check failed" and NO plaintext is released.
* Nonce: 12 random bytes, new for each message. NEVER reuse a nonce with the same
  key: it reveals P1 XOR P2 and lets attackers forge tags. The app generates a
  fresh nonce every time and has a guard that refuses repeats.

## Key protection
* Generate keys with a cryptographically secure RNG (done by the library).
* Never hard-code keys or store them next to the data; keep them in a key vault,
  hardware module (HSM/TPM) or OS key store, or wrap them with another key
  (envelope encryption, like the hybrid demo).
* Limit who can access keys, rotate them, and wipe them from memory when done.

## AES vs DES
                 DES                      AES
Block size       64 bits                  128 bits
Key size         56 bits (effective)      128 / 192 / 256 bits
Rounds           16                       10 / 12 / 14
Structure        Feistel network          Substitution-permutation network
Brute force      practical (hours/days)   infeasible (2^128 operations at least)
Status           broken, withdrawn 2005   current standard (FIPS 197), fast in hardware
"""

THEORY["rsa_toy"] = """\
## Ideas behind RSA
* Prime numbers: easy to multiply two large primes p and q, extremely hard to
  factor n = p*q back into p and q. RSA's security rests on this.
* Modular arithmetic: all calculations are "mod n" (remainder after division by n).
* Euler's totient phi(n): how many numbers below n are coprime to n.
  For n = p*q, phi(n) = (p-1)(q-1). Euler's theorem: m^phi(n) = 1 (mod n),
  which is why decryption undoes encryption.

## Key generation
1. Choose primes p, q.            2. n = p*q
3. phi = (p-1)(q-1)               4. choose e with gcd(e, phi) = 1
5. d = e^-1 mod phi (extended Euclid), i.e. e*d = 1 (mod phi)
Public key (e, n) is published. Private key (d, n) is kept secret.

## Encrypt / decrypt
c = m^e mod n          m = c^d mod n

## Worked example (also the default values in the form)
p = 61, q = 53  ->  n = 3233, phi = 60 * 52 = 3120
e = 17 (gcd(17, 3120) = 1)
Extended Euclid: 3120 = 183*17 + 9,  17 = 1*9 + 8,  9 = 1*8 + 1
  1 = 9 - 8 = 2*9 - 17 = 2*3120 - 367*17  ->  d = -367 mod 3120 = 2753
Check: 17 * 2753 = 46801 = 15*3120 + 1  OK
m = 65: c = 65^17 mod 3233
  65^2 = 992, 65^4 = 1232, 65^8 = 1547, 65^16 = 789 (all mod 3233)
  65^17 = 789 * 65 = 51285 mod 3233 = 2790
Decrypt: 2790^2753 mod 3233 = 65  (square-and-multiply, shown in the output)

## Why textbook RSA is insecure
No padding: deterministic (same m -> same c), and small m can be attacked.
Real systems use OAEP padding and keys of 2048 bits or more.
"""

THEORY["rsa_oaep"] = """\
## RSA-OAEP
* The library generates two random ~1024-bit primes, n of 2048 bits and e = 65537.
* OAEP (Optimal Asymmetric Encryption Padding) mixes the message with random
  bytes and a hash (SHA-256 here) before the RSA operation. Result: the same
  message encrypts to a different ciphertext every time, and tampering is
  detected during decryption.
* Ciphertext size = key size (256 bytes for RSA-2048).

## Why RSA is not suitable for large messages
* Size limit: the message must fit inside one RSA block after padding:
      k - 2*hLen - 2 = 256 - 64 - 2 = 190 bytes for RSA-2048 with SHA-256.
  Try the "Message too long" test.
* Speed: RSA is roughly 1000x slower than AES. Splitting a large file into
  190-byte RSA blocks would be very slow and the ciphertext larger.
* Solution: hybrid encryption - RSA protects only a 32-byte AES key.

## Wrong private key
Decrypting with any key other than the matching private key makes the OAEP
check fail, so the library raises an error instead of returning garbage.
"""

THEORY["hybrid"] = """\
## Why hybrid encryption
Symmetric (AES)      fast, any size, but both sides need the same secret key.
Asymmetric (RSA)     no shared secret needed, but slow and limited to ~190 bytes.
Hybrid encryption combines both. TLS (HTTPS), PGP e-mail and S/MIME all work
this way.

## Workflow in this demo
Sender (Alice) - knows only Bob's PUBLIC key:
  1. Generate a random 256-bit AES session key.
  2. Encrypt the message with AES-GCM -> nonce, ciphertext, tag.
  3. Encrypt the AES key with Bob's RSA public key (OAEP) -> encrypted key.
  4. Send: encrypted key (256 bytes) + nonce + ciphertext + tag.
Receiver (Bob) - has the PRIVATE key:
  5. RSA-OAEP decrypt the encrypted key -> AES session key.
  6. AES-GCM decrypt and verify the message.

## Failure test
An attacker (Eve) with her own private key cannot unwrap the AES key: RSA-OAEP
decryption fails, so the message stays protected. Modifying the ciphertext is
detected by the GCM tag.
"""

THEORY["sha"] = """\
## SHA-256
* Hash function from the SHA-2 family: any input -> 256-bit (64 hex digit) digest.
* Properties: deterministic, fast, one-way (pre-image resistant), collision
  resistant, and the AVALANCHE EFFECT - changing one bit of input changes about
  half (~128) of the output bits. Use the "Avalanche test" button.

## Why hashing is not encryption
* Encryption is reversible with a key; hashing has no key and cannot be reversed.
* Output length is fixed regardless of input size, so information is lost - you
  cannot get the message back from the digest.
* Anyone can compute the hash of a message, so a plain hash proves integrity only
  if the hash itself is protected; it does not hide data or prove who sent it.

## Typical uses
File integrity checks, digital signatures (sign the hash), blockchains, and -
with a salt and a SLOW algorithm such as bcrypt / scrypt / Argon2 - password
storage. Plain SHA-256 alone is too fast for storing passwords.
"""

THEORY["hmac"] = """\
## HMAC-SHA256
HMAC(K, m) = H( (K XOR opad) || H( (K XOR ipad) || m ) )
A keyed hash: only someone who knows the secret key can produce the correct tag.

## Integrity vs message authentication
* Integrity: the message was not changed. (A plain hash can show this only if the
  hash travels over a trusted channel.)
* Message authentication: the message came from someone holding the shared key.
  An attacker who changes the message cannot compute a new valid tag without the
  key. HMAC gives both.
* HMAC does NOT give confidentiality (the message is not hidden) and not
  non-repudiation (both sides know the key, so either could have made the tag -
  digital signatures solve that).

## Verification
The receiver recomputes HMAC with the shared key and compares it to the received
tag using a constant-time comparison (hmac.compare_digest) to avoid timing
attacks. Changing one character of the message or the key -> verification fails.
"""

THEORY["otp"] = """\
## HOTP (RFC 4226) - counter based
code = Truncate( HMAC-SHA1(secret, counter) ) mod 10^6
* Client and server share a secret and a counter. Each new code uses counter+1.
* After a successful login the server moves its counter past the used value,
  so a code can never be used twice (replay protection).
* Look-ahead window: if the user generated codes without logging in, the server
  accepts the next few counters and re-synchronises.

## TOTP (RFC 6238) - time based (Google/Microsoft Authenticator)
counter = floor(current Unix time / 30 seconds)
* A code is valid for one 30-second time step.
* Time synchronisation: phone and server clocks must roughly agree. The server
  accepts +/- 1 step (valid_window = 1) to tolerate small drift and slow typing.
  Codes from older steps are rejected as expired.

## The shared secret
* A random Base32 string created by the server during enrolment and given to the
  user once, normally as a QR code containing an otpauth:// URI.
* Anyone who has the secret can generate valid codes, so it must be stored
  encrypted on the server and never sent again. The secrets in this app are
  random TEST data.

## Why OTP helps
A stolen password alone is no longer enough: the attacker also needs the device
holding the secret (two-factor authentication). Phishing in real time is still
possible, which is why FIDO2/passkeys are even stronger.
"""

THEORY["threats"] = """\
## Threat 1 - Eavesdropping and tampering on an untrusted network
Scenario: a student uses café Wi-Fi to log in to the university portal. An
attacker on the same network runs a rogue access point (man-in-the-middle),
reads the traffic and changes data in transit.
Modern protection:
* TLS 1.3 (HTTPS) = hybrid encryption: ECDHE/RSA key exchange + AES-GCM or
  ChaCha20-Poly1305 for the data, exactly the idea of the Hybrid page.
* Certificates and digital signatures (RSA/ECDSA) authenticate the server so the
  attacker cannot impersonate it.
* The AEAD tag (GCM) detects any modification of packets.

## Threat 2 - Stolen password database and credential stuffing
Scenario: attackers break into a web server and copy the users table, or reuse
passwords leaked from another site to log in.
Modern protection:
* Store passwords as salted, slow hashes (Argon2id / bcrypt / scrypt) - never in
  plain text and never as plain SHA-256 (too fast to brute-force).
* Two-factor authentication with TOTP: a leaked password alone is useless without
  the shared secret on the user's phone.
* Rate limiting / lockout on login, and encrypting the TOTP secrets at rest.

## Threat 3 - Forged or modified API requests / messages
Scenario: an attacker changes the amount in a payment request or a webhook
message between two systems.
Modern protection:
* HMAC-SHA256 over the request with a shared secret (used by Stripe, AWS
  signatures, JWT HS256), verified in constant time; include a timestamp or
  nonce to stop replays.
* Or digital signatures when the receiver must not be able to forge messages.

## Threat 4 - Lost or stolen laptop / backup disk
Scenario: a laptop with student records is stolen.
Modern protection:
* Full-disk encryption with AES (BitLocker, FileVault) and keys protected by the
  TPM plus a PIN; encrypted backups using envelope (hybrid) encryption.

## Limitations of this application
* Educational only. Classical ciphers and DES are broken and must not protect
  real data.
* Keys exist only in memory while the app runs; there is no secure key storage,
  user authentication or key rotation.
* RSA keys here are generated on the spot; real systems need certificates to
  prove which public key belongs to whom.
* The OTP demo keeps the secret on screen so it can be explained - a real server
  never shows it again after enrolment.
"""
