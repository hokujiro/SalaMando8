#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -x .rust-local/cargo/bin/cargo ]; then
 export CARGO_HOME="$PWD/.rust-local/cargo" RUSTUP_HOME="$PWD/.rust-local/rustup"
 export PATH="$CARGO_HOME/bin:$PATH"
fi
cargo build --release --locked
app="Sala.app/Contents"
mkdir -p "$app/MacOS" "$app/Resources/motor/cuentas"
cp sala.py escena.py taller.py modelos.py biblioteca.py supervision.py direccion.py exploracion.py iniciativas.py tableros.py produccion.py cine.py plato.py motor.py scheduler.py providers.py commands.py workspaces.py procesos.py bucles.py memoria.py consumo.py "$app/Resources/motor/"
cp cuentas/*.command "$app/Resources/motor/cuentas/"
cp target/release/sala "$app/MacOS/Sala.new"
mv "$app/MacOS/Sala.new" "$app/MacOS/Sala"
cp src/Info.plist "$app/Info.plist"
if [ -f src/Sala.icns ]; then cp src/Sala.icns "$app/Resources/Sala.icns"; fi
codesign --force --sign - Sala.app
