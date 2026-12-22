// Blocking notes from the map drawings, indexed in the same order as wardrobe.
// View yaw, head turn and tilt, torso lean (degrees), stance, left / right
// gestures as seen by the viewer, hair fall, trouser cut and shoe color.
const poses=[
 [22,9,-3,  1,'broad','loose','pocket', 0,1.10,'282632'], // Sidney
 [35,15,1,  4,'step','pocket','pocket', 0,1.06,'e1eaf2'], // Ankit
 [29,9,-4, -4,'broad','loose','waist', 0,1,'302e32'], // Jim
 [31,12,-2,-7,'wide','pocket','pocket', 0,1.05,'201e1e'], // Miguel
 [29,13,-3,-5,'bend','tool','pocket', 0,.99,'573923'], // Benoit
 [31,3,2,  0,'broad','loose','waist', 0,1,'edeff2'], // Feng
 [33,14,3, 4,'step','support','cradle',0,1.02,'eeedea'], // Max
 [21,11,1, 3,'step','lapel','pocket',0,1.13,'f6f4ec'], // Manny
 [18,7,-4, 4,'step','cup','peace',.598,1.04,'fcf2e1'], // Kasey
 [19,9,-1,-2,'narrow','pocket','pocket',.367,1.21,'252022'], // Ameerah
 [18,4,-2, 2,'broad','loose','pocket',0,1.14,'343437'], // Sergio
 [12,7,0,  0,'broad','wave','waist',0,1,'27364b'], // Original guide
 [25,5,3, -4,'step','wave','pocket',0,.99,'a3acb5'], // Adam
 [30,17,1,-2,'cross','pocket','pocket',0,1.06,'f4f0e9'], // Trent
 [15,9,3, -2,'wide','flower','waist',.336,1.24,'d6cbb8'], // Daniela
 [28,13,-4,-4,'knee','pocket','pocket',0,1,'657270'], // Constantine
 [17,8,3,-4,'wide','loose','waist',.427,1.23,'f8f7f0'], // Tracy
 [34,8,0, 2,'step','pocket','pocket',0,1.03,'383538'], // Bokai
 [29,14,-6,3,'broad','greet','waist',0,1.08,'dfe7f1'], // Maïsha
 [23,14,-6,-4,'wide','loose','waist',.368,1.05,'2b2426'], // Hyery
 [20,3,2, 3,'broad','soda','waist',.523,1,'a52437'], // Karla
 [14,10,-4,3,'broad','dog','waist',.534,1,'25252a'], // Zoë
 [32,12,2, 1,'narrow','bag','leash',0,1,'302523'], // Tammy
 [18,14,-3,-4,'wide','bread','waist',.561,1.31,'ece8e1'], // Evelyn
 [30,6,-1,-4,'cross','pocket','pocket',.193,1.06,'2d3648'], // Mark
 [35,24,-8,3,'step','mic','pocket',.548,1.08,'faf4e8'], // Ananeah
 [23,6,2,  3,'broad','loose','waist',0,1,'30334c'], // Sonny
 [16,8,4,  4,'wide','pocket','pocket',.549,1.37,'24232a'], // Evie
 [18,3,3,  6,'wide','loose','waist',.503,1.31,'25262b'], // Sophia
 [26,14,-5,5,'kick','point','out',.362,1,'19191d'], // Jasmin
 [29,11,-2,3,'step','pocket','pocket',0,1.08,'344155'], // James
 [21,15,-1,1,'broad','loose','waist',0,1,'eff1ec'], // Tyler
 [34,16,3,-7,'ankle','pocket','pocket',.596,.96,'2d2526'], // Nancy
 [20,13,-1,1,'step','loose','waist',.424,1.24,'201e22'], // Elliot
 [24,10,2, 2,'bend','racket','thumb',.323,1,'344550'], // Jeff
 [29,10,1, 0,'crouch','down','cat',0,1.12,'212328'], // Bokai, snow
 [-22,-39,3,4,'ride','bread','out',.566,1.12,'272731'], // Evelyn, snow
 [-13,-2,1,-5,'run','run','run',0,1,'f8f9f6'] // Tyler, running
]
export function portraitPose(id){
 const [angle,turn,tip,lean,stance,left,right,fall,cut,shoe]=poses[id]
 const rad=Math.PI/180
 return {angle:angle*rad,turn:turn*rad,tip:tip*rad,lean:lean*rad,stance,left,right,fall,cut,shoe}
}

// Feet stay on these marks while the hips move. X and Z are in model space.
// The last two values specify how far each shoe turns away from the camera.
export const marks={
 broad:[-.154,-.024,.151,.049,-.52,.19],
 wide:[-.161,.041,.174,-.042,-.48,.12],
 narrow:[-.088,.063,.105,-.058,-.32,.07],
 step:[-.156,.024,.134,-.019,-.52,.285],
 bend:[-.091,.109,.09,-.069,-.16,.012],
 knee:[.072,.089,.095,-.061,-.51,-.09],
 cross:[.057,.119,-.052,-.169,-.29,.11],
 ankle:[-.093,.083,-.039,-.23,-.27,-.084],
 kick:[-.046,0,.238,-.414,-.23,.06],
 crouch:[-.213,.01,.226,0,-.24,.4],
 ride:[-.139,.035,.242,-.051,-.58,-.22]
}

// Elbow and wrist targets relative to the upper body. The other arm mirrors X.
export const gestures={
 loose:[.218,.204,-.012, .217,-.034,.034],
 out:[.305,.232,.01, .461,.051,-.005],
 pocket:[.266,.209,-.058, .155,.076,.059],
 waist:[.354,.254,-.02, .185,.139,.119],
 lapel:[.258,.201,.094, .125,.341,.151],
 dog:[.232,.198,.018, .262,-.025,.108],
 tool:[.28,.228,.15, .365,.411,.265],
 cup:[.284,.225,.116, .322,.395,.251],
 soda:[.288,.231,.118, .322,.413,.244],
 mic:[.193,.202,.138, .143,.375,.211],
 bread:[.278,.249,.181, .416,.409,.221],
 flower:[.267,.22,.104, .4,.398,.165],
 wave:[.317,.278,.144, .346,.496,.241],
 greet:[.312,.266,.108, .444,.428,.216],
 peace:[.317,.244,.116, .366,.471,.169],
 point:[.275,.26,.134, .278,.461,.244],
 support:[.254,.221,.168, .035,.184,.235],
 cradle:[.237,.222,.133,-.009,.295,.265],
 bag:[.233,.201,.066, .217,-.015,.109],
 leash:[.283,.203,.023,.109,.09,.172],
 racket:[.35,.29,.076, .307,.469,.216],
 thumb:[.33,.247,.052, .242,.39,.216],
 down:[.198,.263,.208, .069,.048,.297],
 cat:[.204,.246,.176, .028,.425,.256]
}
