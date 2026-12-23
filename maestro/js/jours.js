// Le jour d'un geste (la fin de son identifiant, GESTE) et celui d'aujourd'hui, comme le
// Planning les dit sur sa semaine : « jeudi 24 décembre, tâches prévues ».
var MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
function dire(d) { return '.*[^0-9]' + d.getDate() + '(er)?.' + MOIS[d.getMonth()] + '.*'; }
output.cejour = dire(new Date());
output.jourFait = dire(new Date(GESTE.slice(-10) + 'T12:00:00'));
