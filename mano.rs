use std::{
    env, fs,
    io::{self, Read, Write},
    path::Path,
    process::{Command, Stdio},
};
const MAX: usize = 256 * 1024;
fn stty(args: &[&str]) -> io::Result<String> {
    let out = Command::new("/bin/stty")
        .args(args)
        .stdin(Stdio::inherit())
        .output()?;
    if !out.status.success() {
        return Err(io::Error::other(
            String::from_utf8_lossy(&out.stderr).to_string(),
        ));
    }
    Ok(String::from_utf8_lossy(&out.stdout).trim().to_owned())
}
struct Term(String);
impl Drop for Term {
    fn drop(&mut self) {
        let _ = stty(&[&self.0]);
        let _ = write!(io::stdout(), "\x1b[0m\x1b[?25h\x1b[?1049l");
        let _ = io::stdout().flush();
    }
}
fn size() -> (usize, usize) {
    let mut ws = [0u16; 4];
    extern "C" {
        fn ioctl(fd: i32, req: i32, ...) -> i32;
    }
    // Linux TIOCGWINSZ. Serial consoles commonly report a zero size.
    unsafe {
        ioctl(0, 0x5413, ws.as_mut_ptr());
    }
    let dim = |n: u16, fallback: usize| {
        if n == 0 {
            fallback
        } else {
            usize::from(n).min(300)
        }
    };
    (dim(ws[0], 24).max(5), dim(ws[1], 80).max(16) - 1)
}
fn byte() -> io::Result<u8> {
    // Read one byte without buffering the rest of a terminal escape sequence.
    extern "C" {
        fn read(fd: i32, buf: *mut u8, n: usize) -> isize;
    }
    let mut b = 0;
    if unsafe { read(0, &mut b, 1) } != 1 {
        return Err(io::Error::other("terminal disconnected"));
    }
    Ok(b)
}
fn key() -> io::Result<char> {
    let b = byte()?;
    if b == 27 {
        // A lone Escape must not consume the next command.
        #[repr(C)]
        struct Poll {
            fd: i32,
            events: i16,
            revents: i16,
        }
        extern "C" {
            fn poll(p: *mut Poll, n: usize, ms: i32) -> i32;
        }
        let mut p = Poll {
            fd: 0,
            events: 1,
            revents: 0,
        };
        let mut seq = Vec::new();
        for _ in 0..10 {
            if unsafe { poll(&mut p, 1, 100) } <= 0 {
                break;
            }
            let c = byte()?;
            seq.push(c);
            if seq.len() > 1 && (64..=126).contains(&c) {
                break;
            }
        }
        return Ok(match seq.as_slice() {
            b"[A" | b"OA" => '\x10',
            b"[B" | b"OB" => '\x0e',
            b"[C" | b"OC" => '\x06',
            b"[D" | b"OD" => '\x02',
            b"[H" | b"OH" | b"[1~" => '\x01',
            b"[F" | b"OF" | b"[4~" => '\x05',
            b"[3~" => '\x04',
            b"[5~" => '\x19',
            b"[6~" => '\x16',
            _ => '\x1b',
        });
    }
    if b < 128 {
        return Ok(b as char);
    }
    let n = match b {
        194..=223 => 2,
        224..=239 => 3,
        240..=244 => 4,
        _ => return Ok('\x00'),
    };
    let mut data = [0; 4];
    data[0] = b;
    for b in &mut data[1..n] {
        *b = byte()?;
    }
    Ok(std::str::from_utf8(&data[..n])
        .ok()
        .and_then(|s| s.chars().next())
        .unwrap_or('\x00'))
}
fn clean(c: char) -> char {
    if c.is_ascii_graphic() || c == ' ' {
        c
    } else {
        '?'
    }
}
fn clip(s: &str, w: usize) -> String {
    s.chars().map(clean).take(w).collect()
}
fn load(name: &str) -> io::Result<String> {
    if name.is_empty() {
        return Ok(String::new());
    }
    match fs::symlink_metadata(name) {
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(String::new()),
        Ok(m) if m.is_file() && m.len() <= MAX as u64 => (),
        _ => {
            return Err(io::Error::other(
                "Expected a regular text file up to 256 KiB",
            ))
        }
    }
    let mut s = String::new();
    fs::File::open(name)?
        .take(MAX as u64 + 1)
        .read_to_string(&mut s)?;
    if s.len() > MAX || s.contains('\0') {
        return Err(io::Error::other("Invalid text file"));
    }
    Ok(s)
}
fn save(name: &str, lines: &[Vec<char>], ending: &str) -> io::Result<()> {
    let path = Path::new(name);
    let tmp = path.with_file_name(format!(".mano-{}.tmp", std::process::id()));
    let mut file = fs::OpenOptions::new()
        .create_new(true)
        .write(true)
        .open(&tmp)?;
    let result = (|| {
        let content = lines
            .iter()
            .map(|r| r.iter().collect::<String>())
            .collect::<Vec<_>>()
            .join(ending);
        if content.len() > MAX {
            return Err(io::Error::other("File exceeds 256 KiB"));
        }
        file.write_all(content.as_bytes())?;
        file.sync_all()?;
        fs::rename(&tmp, path)
    })();
    if result.is_err() {
        let _ = fs::remove_file(tmp);
    }
    result
}
fn edit(mut name: String) -> io::Result<()> {
    let text = load(&name)?;
    let ending = if text.contains("\r\n") { "\r\n" } else { "\n" };
    let mut lines: Vec<Vec<char>> = text.split(ending).map(|s| s.chars().collect()).collect();
    let (mut x, mut y, mut top, mut left) = (0usize, 0usize, 0usize, 0usize);
    let mut dirty = false;
    let mut quit = false;
    let mut prompt: Option<String> = None;
    let mut cut = None;
    let mut msg = String::from("RAM only | Relative files are in /tmp");
    let mut prev: Vec<String> = Vec::new();
    let _term = Term(stty(&["-g"])?);
    stty(&["raw", "-echo"])?;
    print!("\x1b[?1049h\x1b[2J");
    loop {
        let (h, w) = size();
        let rows = h - 3;
        let margin = (lines.len().to_string().len() + 2).max(4);
        let width = w - margin;
        top = top.min(y).max((y + 1).saturating_sub(rows));
        left = left.min(x).max((x + 1).saturating_sub(width));
        let label = if name.is_empty() { "[new]" } else { &name };
        let title = clip(
            &format!(" mano {} {}", if dirty { "*" } else { " " }, label),
            w,
        );
        let mut screen = vec![format!("\x1b[7m{title:w$}\x1b[0m")];
        for i in top..top + rows {
            screen.push(if let Some(line) = lines.get(i) {
                let s: String = line
                    .iter()
                    .skip(left)
                    .take(width)
                    .map(|&c| if c == '\t' { '>' } else { clean(c) })
                    .collect();
                format!(
                    "\x1b[36m{:>n$}{}\x1b[0m{}",
                    i + 1,
                    if left > 0 { "<" } else { " " },
                    s,
                    n = margin - 1
                )
            } else {
                String::new()
            })
        }
        let (cy, cx) = if let Some(ref path) = prompt {
            let s = format!("Save: {}", clip(path, 512));
            let s = &s[s.len().saturating_sub(w - 1)..];
            screen.push(s.to_owned());
            (h - 1, s.len() + 1)
        } else {
            screen.push(clip(&format!("{}:{}  {}", y + 1, x + 1, msg), w));
            (y - top + 2, margin + x - left + 1)
        };
        let help = if prompt.is_some() {
            " Enter Write   ^C Cancel"
        } else if quit {
            " Y Save   N Discard   ^C Cancel"
        } else {
            " ^X Exit  ^S Save  ^O Save as  ^K Cut line  ^U Paste  ^Q Quit"
        };
        screen.push(format!("\x1b[7m{:w$}\x1b[0m", clip(help, w)));
        let mut frame = String::from("\x1b[?25l");
        for (i, s) in screen.iter().enumerate() {
            if prev.get(i) != Some(s) {
                frame.push_str(&format!("\x1b[{};1H\x1b[2K{}", i + 1, s))
            }
        }
        prev = screen;
        print!("{frame}\x1b[{cy};{cx}H\x1b[?25h");
        io::stdout().flush()?;
        let mut k = key()?;
        msg.clear();
        if let Some(ref mut path) = prompt {
            match k {
                '\r' | '\n' if !path.is_empty() => {
                    if path != &name && Path::new(path).symlink_metadata().is_ok() {
                        msg = "File exists. Choose a new name.".into();
                        prompt = None;
                        quit = false;
                        continue;
                    }
                    name = prompt.take().unwrap();
                    k = '\x13';
                }
                '\x03' | '\x1b' => {
                    prompt = None;
                    quit = false;
                    continue;
                }
                '\x08' | '\x7f' => {
                    path.pop();
                    continue;
                }
                c if c.is_ascii_graphic() || c == ' ' => {
                    if path.len() < 500 {
                        path.push(c)
                    }
                    continue;
                }
                _ => continue,
            }
        } else if quit {
            match k {
                'y' | 'Y' => k = '\x13',
                'n' | 'N' => break,
                _ => {
                    quit = false;
                    continue;
                }
            }
        }
        match k {
            '\x18' | '\x11' => {
                if !dirty {
                    break;
                }
                quit = true;
                msg = "Save changes?".into()
            }
            '\x0f' => prompt = Some(name.clone()),
            '\x13' => {
                if name.is_empty() {
                    prompt = Some(String::new());
                    continue;
                }
                match save(&name, &lines, ending) {
                    Ok(()) => {
                        dirty = false;
                        if quit {
                            break;
                        }
                        msg = "Saved in RAM".into()
                    }
                    Err(e) => {
                        quit = false;
                        msg = format!("Save failed: {e}")
                    }
                }
            }
            '\x10' => y = y.saturating_sub(1),
            '\x0e' => y += 1,
            '\x19' => y = y.saturating_sub(rows),
            '\x16' => y += rows,
            '\x01' => x = 0,
            '\x05' => x = lines[y].len(),
            '\x02' => {
                if x > 0 {
                    x -= 1
                } else if y > 0 {
                    y -= 1;
                    x = lines[y].len()
                }
            }
            '\x06' => {
                if x < lines[y].len() {
                    x += 1
                } else if y + 1 < lines.len() {
                    y += 1;
                    x = 0
                }
            }
            '\x08' | '\x7f' => {
                if x > 0 {
                    x -= 1;
                    lines[y].remove(x);
                    dirty = true
                } else if y > 0 {
                    let tail = lines.remove(y);
                    y -= 1;
                    x = lines[y].len();
                    lines[y].extend(tail);
                    dirty = true
                }
            }
            '\x04' => {
                if x < lines[y].len() {
                    lines[y].remove(x);
                    dirty = true
                } else if y + 1 < lines.len() {
                    let next = lines.remove(y + 1);
                    lines[y].extend(next);
                    dirty = true
                }
            }
            '\r' | '\n' => {
                let tail = lines[y].split_off(x);
                y += 1;
                lines.insert(y, tail);
                x = 0;
                dirty = true
            }
            '\x0b' => {
                cut = Some(lines.remove(y));
                if lines.is_empty() {
                    lines.push(vec![])
                }
                x = 0;
                dirty = true
            }
            '\x15' => {
                if let Some(ref c) = cut {
                    lines.insert(y, c.clone());
                    y += 1;
                    x = 0;
                    dirty = true
                }
            }
            '\t' => {
                let n = 4 - x % 4;
                for _ in 0..n {
                    lines[y].insert(x, ' ');
                    x += 1
                }
                dirty = true
            }
            c if !c.is_control() => {
                lines[y].insert(x, c);
                x += 1;
                dirty = true
            }
            _ => (),
        }
        y = y.min(lines.len() - 1);
        x = x.min(lines[y].len());
    }
    Ok(())
}
fn main() {
    let name = env::args().nth(1).unwrap_or_default();
    if name == "--help" {
        println!("mano [file]   Relative files use /tmp. Ctrl+S saves, Ctrl+X exits.");
        return;
    }
    if let Err(e) = edit(name) {
        eprintln!("mano: {e}");
        std::process::exit(1)
    }
}
