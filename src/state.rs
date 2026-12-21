use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::fs::{File, OpenOptions};
use std::io::{self, Write};
use std::os::unix::fs::OpenOptionsExt;
use std::path::PathBuf;

// La vista nativa y la web comparten la misma instantánea por puerto. Cada escritura
// compara la versión anterior de la clave para no pisar otra ventana.
pub struct Store {
    path: PathBuf,
    items: BTreeMap<String, String>,
}

impl Store {
    pub fn open(path: PathBuf) -> io::Result<Self> {
        let items = match File::open(&path) {
            Ok(file) => serde_json::from_reader(file)?,
            Err(e) if e.kind() == io::ErrorKind::NotFound => BTreeMap::new(),
            Err(e) => return Err(e),
        };
        Ok(Self { path, items })
    }
    pub fn read(&self) -> Value {
        json!(self.items)
    }
    pub fn update(&mut self, data: &Value) -> io::Result<u16> {
        let Some(updates) = data.as_object() else {
            return Ok(400);
        };
        let mut next = self.items.clone();
        for (key, change) in updates {
            let Some(value) = change["value"].as_str() else {
                return Ok(400);
            };
            if key.is_empty()
                || key.len() > 120
                || !key
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b"_-:".contains(&b))
                || serde_json::from_str::<Value>(value).is_err()
            {
                return Ok(400);
            }
            if self.items.get(key).map(String::as_str) == Some(value) {
                continue;
            }
            if change.get("old") != Some(&json!(self.items.get(key))) {
                return Ok(409);
            }
            next.insert(key.clone(), value.to_string());
        }
        if self.items == next {
            return Ok(200);
        }
        let temp = self.path.with_extension("tmp");
        let mut file = OpenOptions::new()
            .create(true)
            .mode(0o600)
            .truncate(true)
            .write(true)
            .open(&temp)?;
        serde_json::to_writer(&mut file, &next)?;
        file.flush()?;
        file.sync_all()?;
        std::fs::rename(temp, &self.path)?;
        self.items = next;
        Ok(200)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn persistent_and_conflict_safe() {
        let path = std::env::temp_dir().join(format!("sala-test-{}.json", std::process::id()));
        let mut store = Store::open(path.clone()).unwrap();
        let data = json!({"team":{"old":null,"value":"[1]"}});
        assert_eq!(store.update(&data).unwrap(), 200);
        assert_eq!(store.update(&data).unwrap(), 200);
        assert_eq!(
            store
                .update(&json!({"../x":{"old":null,"value":"[]"}}))
                .unwrap(),
            400
        );
        assert_eq!(
            store
                .update(&json!({"team":{"old":null,"value":"[2]"}}))
                .unwrap(),
            409
        );
        assert_eq!(Store::open(path.clone()).unwrap().read()["team"], "[1]");
        std::fs::remove_file(path).unwrap();
    }
}
