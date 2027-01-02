// Run in the loaded, local T43 research replay. No external libraries needed.
(async()=>{
   function check(cond,msg){if(!cond)throw Error(msg)}
   let total=0
   for(const m of ["X","B","E1","E2","N","K"])for(const a of ["V","I","R"]){
     $("mode").value=m;$("arm").value=a;setup()
     check(group.length===400&&mode===m,"sample")
     for(let k=0;k<4;k++){
       if($("filter").options[k].disabled)continue
       $("filter").value=k;pick();move(1)
       const d=current()
       check(k===0||category(d)===k,'filter')
       for(const fld of [0,1])for(let n=0;n<=28;n++){
         $("display").value=fld;seek(n)
         for(const [i,p] of [a,"T"].entries()){
           const el=document.querySelectorAll("article")[i],r=d.runs[m][p][n]
           check(el.querySelectorAll(".next").length===+!!n,'probe')
           const cells=[...el.querySelectorAll(".cell")]
           check(cells.map(c=>c.textContent).join("")===r[fld],'prediction')
           check(cells.every((c,j)=>c.classList.contains("wrong")===(truth(d,n)[j]!==r[fld][j])),'mistakes')
           check(parseInt(el.querySelectorAll("strong")[0].textContent)===r[7],'delta')
           check(parseInt(el.querySelectorAll("strong")[1].textContent)===49-count(d,n,p),'correct')
           check(parseInt(el.querySelectorAll("strong")[2].textContent)===r[6],'points')
           check(el.querySelectorAll(".track button").length===28,'history')
           total++
         }
       }
     }
   }
   example(0);let alts=0
   for(const d of group){
     $("case").value=d.id;selectCase()
     check($("choices").hidden===!d.forks.length,"visibility")
     for(const [j,pts] of d.forks){
       const b=$("points").children[j]; check(!b.disabled,"enabled");b.click()
       check($("result").textContent.includes("累计 "+pts+" 分"),"alternative score");alts++
     }
   }
   check(alts===11983,"branches");example(1);check(category(current())===2,"loss")
   example(3);check(current().runs.B.T[t][2]==="validated",'burst')
   example(2);check(current().runs.X.T[t][5]===3,'third')
   example(0);check(category(current())===1,"gain")
   $("less").click();check(t===22,"back");$("more").click();check(t===23,"advance")

   return ['rendered and checked frames',total,document.body.scrollWidth,innerWidth]
 })()
