"use strict";
const $ = id => document.getElementById(id);
const baseFields = ["default_domain","natural_start","sequence_domain","sequence_start"];
const conventions = {
  dependency:["Witness scope",["uniform","One fixed choice"],["per_input","May vary by input"]],
  endpoints:["Interval endpoints",["open","Both excluded"],["closed","Both included"]],
  angle_unit:["Angle unit",["degrees","Degrees"],["radians","Radians"]],
  log_base:["Logarithm base",["e","e"],["2","2"],["10","10"]],
  increasing:["Increasing",["strict","Strict"],["weak","Ties allowed"]],
  parallel_edges:["Parallel edges",["allowed","Allowed"],["forbidden","Forbidden"]],
  division:["Division by zero",["partial","Exclude zero"],["total","Total inverse"]]
};
const fields = [...baseFields,...Object.keys(conventions)];
for(const [id,[name,...options]] of Object.entries(conventions)){
  const label=node("label",name),select=node("select","");
  select.id=id;
  select.add(new Option("Ask if needed",""));
  for(const [key,title] of options)select.add(new Option(title,key));
  label.append(select);
  $("conventions").append(label);
}
const samples = {
  nested:["For every real number x, there exists a real number y such that y > x."],
  fixed:["A single rational number b can be chosen so that every rational number t does not exceed b."],
  scope:["A real number b works for every real x, x < b."],
  range:["Find a rational number r between three and seven."],
  words:["The square of every negative real number is positive."],
  log:["Calculate log 64."],
  missing:["No term of the sequence is zero.",{sequence_domain:"Int"}],
  proof:["Prove that the square of a real number is nonnegative."],
  find:["Find a rational number x such that x is strictly between one and four."],
  solutions:["Determine all integers n such that n² ≤ 9."],
  interval:["The open interval (1,4) contains a rational number."],
  condition:["For every natural x, if x ≥ 0, then x² > 0.",{natural_start:"0"}],
  domain:["For every number t, t + 1 > t."]
};
const labels = {all:"For every",some:"There exists",unique:"Exactly one",solutions:"Solution set",
  if:"Implication",iff:"Equivalence",or:"Inclusive or",and:"And",xor:"Exclusive or",not:"Negation",
  apply:"Sequence",variable:"Variable",literal:"Constant",neg:"Negative"};
for(const key of ["default_domain","sequence_domain"]){
  for(const [value,text] of Object.entries({"":"Ask if needed",Nat:"ℕ  Naturals",Int:"ℤ  Integers",Rat:"ℚ  Rationals",Real:"ℝ  Reals"}))
    $(key).add(new Option(text,value));
}
function node(tag, text) {
  const item = document.createElement(tag);
  item.textContent = text;
  return item;
}
function branch(n){
  const li=node("li","");
  const type = n.operator==="apply" ? n.domain+" → "+n.type :
    n.domain ? "binds "+n.domain+" · "+n.type : n.type;
  li.append(node("b",[labels[n.operator]||n.operator,n.name].filter(Boolean).join(" ")),node("em",type));
  if(n.permitted_dependencies){
    li.append(node("span",n.permitted_dependencies.length ?
      "May depend on "+n.permitted_dependencies.join(", ") : "Fixed before any later universal choices"));
  }
  if(n.arguments){
    const children=node("ul","");
    children.append(...n.arguments.map(branch));
    li.append(children);
  }
  return li;
}
function view(json){
  $("tree").hidden=json;
  $("json").hidden=!json;
  $("treeBtn").setAttribute("aria-pressed",String(!json));
  $("jsonBtn").setAttribute("aria-pressed",String(json));
}
$("treeBtn").onclick=()=>view(false);
$("jsonBtn").onclick=()=>view(true);
function status(text, attention=false){
  $("status").textContent=text;
  $("status").classList.toggle("attention",attention);
}
let revision=0;
function clearOutput(message){
  revision++;
  $("response").hidden=true;
  $("idle").hidden=false;
  $("idle").textContent=message;
  status("Ready");
}
function render(r){
  $("idle").hidden=true;
  $("response").hidden=false;
  $("task").textContent="Task · "+({proof:"Proof request",decision:"Decision",witness:"Witness construction",
    solutions:"Find all solutions",definition:"Definition",proposition:"Proposition"})[r.task];
  $("issue").hidden=!!r.ast;
  $("accepted").hidden=!r.ast;
  $("normalized").hidden=!r.normalized_english;
  $("normalized").open=false;
  $("rewritten").textContent=r.normalized_english||"";
  $("answers").replaceChildren();
  if(!r.ast){
    status(r.question?"Clarification needed":"Unsupported",true);
    $("category").textContent=r.category.replaceAll("_"," ");
    $("reason").textContent=r.reason;
    $("question").textContent=r.question||"Try a more explicit statement with named variables.";
    if(r.question && fields.includes(r.clarification_topic)){
      const field=$(r.clarification_topic);
      if(field.value && r.category!=="context_conflict"){
        status("Needs rephrasing",true);
        $("question").textContent="You already supplied this convention. The grammar could not use it here. Try explicit variables and inequalities.";
        return;
      }
      for(const choice of field.options){
        if(!choice.value)continue;
        const button=node("button",choice.textContent);
        button.type="button";
        button.onclick=()=>{
          field.value=choice.value;
          if(!baseFields.includes(field.id))$("extra").open=true;
          inspect();
        };
        $("answers").append(button);
      }
    }
    return;
  }
  status("Translated");
  $("formula").textContent=r.mathematics;
  $("notes").textContent=r.notes.join(" ");
  $("warning").hidden=!r.diagnostics.validity_warning;
  $("warning").textContent=r.diagnostics.validity_warning||"";
  $("simplification").hidden=!r.diagnostics.optional_simplification;
  $("simplification").open=false;
  $("simple").textContent=r.diagnostics.optional_simplification||"";
  $("tree").replaceChildren(branch(r.ast));
  $("json").textContent=JSON.stringify(r.ast,null,2);
}
async function inspect(){
  const version=++revision;
  const context={};
  for(const key of ($("engine").value==="stage25"?fields:baseFields)){
    const v=$(key).value;
    if(v) context[key]=key.endsWith("_start")?Number(v):v;
  }
  try{
    const response=await fetch("/translate",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({statement:$("statement").value,context,engine:$("engine").value})});
    const result=await response.json();
    if(version!==revision)return;
    if(!response.ok)throw Error(result.error);
    render(result);
  }catch(e){
    if(version===revision)clearOutput("Unable to translate. Check that the local server is running. "+e.message);
  }
}
function load(key){
  const [text,settings={}]=samples[key]||[""];
  $("statement").value=text;
  for(const k of fields)$(k).value=settings[k]||"";
  clearOutput("Enter a statement and choose Inspect statement.");
  if(text)inspect();
}
$("example").onchange=e=>load(e.target.value);
$("engine").onchange=()=>{
  $("extra").hidden=$("engine").value!=="stage25";
  clearOutput("Engine changed.");
  if($("statement").value.trim())inspect();
};
$("reset").onclick=()=>{$("example").value="";load("");$("statement").focus()};
$("statement").oninput=()=>{$("example").value="";clearOutput("Statement edited. Inspect again to update.")};
for(const field of fields)$(field).onchange=()=>clearOutput("Context changed. Inspect again to update.");
$("input").onsubmit=e=>{e.preventDefault();inspect()};
$("statement").onkeydown=e=>{if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();inspect()}};
$("engine").value="stage25";
$("example").value="fixed";
load("fixed");
