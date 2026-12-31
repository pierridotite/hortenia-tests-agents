// Le compte de test de ce passage (EMAIL, MOT_DE_PASSE) créé d'avance avec la limite des plantes suivies : ici PostHog est
// coupé, l'interrupteur qui la demande n'est donc jamais lu. L'appli s'y connecte ensuite. Jamais un autre compte.
var API = 'https://admin.hortenia.com'
if (!/^success\+maestro-[a-z]+-\d+(-\w+)?@simulator\.amazonses\.com$/i.test(EMAIL)) throw new Error('compte-limite : pas un compte de ce passage')
var r = http.post(API + '/users/register', { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nom: 'Maestro', email: EMAIL.toLowerCase(), password: MOT_DE_PASSE, limitePlantes: true }) })
if (r.status >= 300) throw new Error('compte-limite : ' + r.status)
console.log('compte-limite : ' + r.status)
