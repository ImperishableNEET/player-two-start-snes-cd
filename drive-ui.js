const ASSET_CHECK = 6;
const BENCH_FIRST_DISC = 95;
const BENCH_NEXT_DISC = 96;
const BENCH_DISC_SET = 0x48414e44;
const DRIVE_LABELS = ['Idle', 'Tray open', 'Spinning up', 'Seeking data', 'Reading data', 'Seeking audio', 'Playing audio'];

function isSharedDrive(machine) {
 return machine?.setId > 0;
}

function renderDrive() {
 const controls = $('swap-controls');
 controls.hidden = !isSharedDrive(deck);
 const report = $('asset-report');
 report.hidden = deck?.id !== BENCH_FIRST_DISC || index !== ASSET_CHECK;
 if (controls.hidden) return;
 const spinning = deck.driveState === 2;
 const suppliedDisc = !spinning && deck.setId === BENCH_DISC_SET && deck.requestedDisc === BENCH_NEXT_DISC;
 $('insert-next').hidden = !suppliedDisc;
 $('swap-file').hidden = suppliedDisc || spinning;
 $('swap-status').textContent = !spinning && deck.requestedDisc
  ? 'Insert disc ' + (suppliedDisc ? '2' : '#' + deck.requestedDisc)
  : (DRIVE_LABELS[deck.driveState] || 'Ready') + (deck.mediaId ? ' · ' + deck.mediaTitle : '');
 if (report.hidden) return;
 const {mem,dv} = deck;
 const request = mem[0x110], applied = mem[0x114], current = mem[0x115];
 const mode = mem[0x116] ? 'CD music' : 'Sample chip';
 report.textContent = ((request === applied && mem[0x124]) ? 'Asset read failed ($' + mem[0x124].toString(16) + ')' : request !== applied ? 'Loading asset ' + (mem[0x111] + 1) : current === 255 ? 'Waiting for asset' : 'Asset ' + (current + 1) + ' on screen')
  + ' · ' + mode + '\n'
  + 'Last transfer ' + dv.getUint16(0x118, true) + ' frames · Data contention ' + deck.cdHoldFrames + ' frames'
  + '\nShared page ' + mem[0x1f1] + ' · 8 KiB staging · 42 bytes to SNES';
}

function insertRunningDisc(bytes, target = deck) {
 if (!target || deck !== target) return;
 try {
  target.swapDisc(bytes);
  render();
 } catch (e) {
  alert(e.message === 'Disc belongs to a different set'
   ? 'This disc belongs to a different game. Use Open disc… to start it.'
   : e.message);
 }
}

function wireDrive(){
$('insert-next').onclick = () => insertRunningDisc(decode(images[4]));
$('swap-file').onclick = () => $('swap-input').click();
$('swap-input').onchange = async (event) => {
 const target = deck;
 const file = event.target.files[0];
 if (!file) return;
 try {
  insertRunningDisc(new Uint8Array(await file.arrayBuffer()), target);
 } catch (error) {
  alert(error.message);
 } finally {
  event.target.value = '';
 }
};

}
