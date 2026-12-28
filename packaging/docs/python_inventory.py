"""Build a static, module-qualified Python reference without importing Qt or CUDA."""
from __future__ import annotations

import ast
import re

# Each definition has one canonical home. The same implementation can also
# appear in multiple curated examples, e.g. run_case and run_step.
TOPICS = {
    "input": "algorithms.data algorithms.data.h5_index algorithms.data.h5_loader algorithms.data.normalization algorithms.data.velocity io.grid case_types core.case_data",
    "dicom": "algorithms.data.dicom",
    "workspace": "io.workspace core.workflow core.pipeline core.models core.artifacts core.preprocessing",
    "segment": "algorithms.segmentation.devices algorithms.segmentation.joint_model algorithms.segmentation.joint_tensorrt algorithms.segmentation.masks io.labels",
    "bgc": "algorithms.data.correction_cache algorithms.phase.background",
    "unwrap": "algorithms.phase.backends algorithms.phase.graphcut algorithms.phase.laplacian algorithms.phase.learned algorithms.phase.nprs algorithms.phase.unwrapping",
    "noise": "algorithms.data.noise",
    "skeleton": "algorithms.centerline.preprocess algorithms.centerline.skeleton algorithms.centerline.graph algorithms.centerline.junctions algorithms.centerline.cycles algorithms.centerline.branches core.geometry_edit",
    "smooth": "algorithms.centerline.paths",
    "placement": "algorithms.planes algorithms.planes.anatomy algorithms.planes.branches algorithms.planes.labels algorithms.planes.landmarks core.plane_rules io.planes",
    "edit": "algorithms.planes.contour core.plane_state",
    "flow": "algorithms.metrics.planes algorithms.metrics.plane_derived algorithms.metrics.sampling algorithms.metrics.support algorithms.metrics.spatial_gradient algorithms.metrics.boundary gradient_config",
    "wss": "algorithms.metrics.wss algorithms.metrics.wall_steps",
    "tke": "algorithms.data.dispersion",
    "pressure": "algorithms.metrics.pressure algorithms.metrics.pressure_comparison algorithms.metrics.virtual_work",
    "vortex": "algorithms.metrics.kinematics",
    "dissipation": "algorithms.metrics.dissipation",
    "pwv": "algorithms.metrics.pwv algorithms.metrics.transit",
    "display": "algorithms.geometry core.display_units",
    "stream": "algorithms.flow.cuda algorithms.flow.streamlines algorithms.flow.display",
    "quality": "quality quality.checks quality.locations quality.completeness",
    "reports": "algorithms.metrics.export io.case_output reporting",
    "videos": "rendering.jobs rendering.videos rendering.qc_videos rendering.content rendering.datasets rendering.style",
    "interfaces": "api cli config core batch.runner batch.processing batch.status runtime.paths runtime.resources runtime.tasks",
}
MODULE_HOME = {m: k for k, names in TOPICS.items() for m in names.split()}
UI_TOPICS = {
    "panels.inputs":"input", "panels.pressure_comparisons":"pressure",
    "panels.measurements":"flow","panels.plots":"flow","panels.review":"quality",
    "panels.engine_setup":"segment","editing.segmentation":"segment","editing.labeler":"segment",
    "editing.landmark_editor":"placement","editing.geometry_editing":"skeleton","editing.editors":"skeleton",
    "editing.contours":"edit","editing.plane_tasks":"edit","editing.plane_editing":"edit",
    "editing.plane_interaction":"edit","display.video":"videos","display.streamline_jobs":"stream",
    "display.measurement_view":"flow","workers":"workspace","app":"workspace","launcher":"interfaces",
    "html_view":"reports","panels.progress":"workspace","panels.action_settings":"workspace",
    "panels.settings":"workspace","panels.workspace_layout":"workspace"
}
FUNC = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPE = (*FUNC, ast.ClassDef)


def home(module, name):
    m = module.removeprefix("pingu.")
    n = name.lower()
    if m in ("pingu","ui"):
        return "interfaces"
    if m == "algorithms.metrics.volume":
        return next((key for key in ("tke","wss","vortex","dissipation","pressure") if key in n), "flow")
    if m.startswith("reports."):
        return "reports"
    if m.startswith("algorithms.flow.") or m.startswith("ui."):
        if re.search(r"pathline|particle|temporalvelocity|temporal_source|release_cohort|polyline_length|tracked_lifetime|trail_",n):
            return "particles"
    if m == "algorithms.geometry":
        if "skeleton" in n or "labels_on_flow" in n:
            return "skeleton"
        if "segmentation" in n or "resample" in n or "cache" in n:
            return "segment"
        if "cross_section" in n or "branch" in n:
            return "edit"
    if m in {"core.pipeline","core.models","ui.app","ui.workers","ui.panels.review","ui.viewer","ui.panels.inputs","case_types"}:
        for token, key in [
            ("pathline|particle","particles"),("streamline","stream"),("pressure","pressure"),
            ("unwrap|dual_venc","unwrap"),("background|bgc","bgc"),("dicom","dicom"),("pcmra|noise","noise"),
            ("pwv","pwv"),("skeleton|graph|hierarchy|junction|cycle_cleanup|loop_path|topology","skeleton"),
            ("segmentation|segmask|labels_|joint_model","segment"),("video","videos"),("qc|quality","quality"),
            ("report|export","reports"),("plane_metrics|measurement","flow"),("plane|placement","placement"),
            ("load_h5|input|calibrat","input"),("marker|display|render","display")]:
            if re.search(token,n):
                return key
    if m.startswith("ui."):
        return UI_TOPICS.get(m[3:],"display")
    return MODULE_HOME[m]


def own_nodes(node):
    for child in ast.iter_child_nodes(node):
        if isinstance(child, SCOPE) or isinstance(child, ast.Lambda):
            continue
        yield child
        yield from own_nodes(child)


def parameters(args):
    pos = [*args.posonlyargs, *args.args]
    rows = []
    def append(arg, value, mode, prefix=""):
        ann = ast.unparse(arg.annotation) if arg.annotation else ""
        default = ast.unparse(value) if value is not None else None
        rows.append([prefix + arg.arg,ann,default,mode])
    for i,(arg,value) in enumerate(zip(pos,[None]*(len(pos)-len(args.defaults))+args.defaults)):
        append(arg,value,"pos" if i<len(args.posonlyargs) else "")
    if args.vararg:
        append(args.vararg,None,"many","*")
    for arg,value in zip(args.kwonlyargs,args.kw_defaults):
        append(arg,value,"kw")
    if args.kwarg:
        append(args.kwarg,None,"many","**")
    return rows


def summary(node):
    if node.returns:
        return ast.unparse(node.returns)
    out = []
    for part in own_nodes(node):
        if isinstance(part, (ast.Yield,ast.YieldFrom)):
            return "yield"
        if not isinstance(part, ast.Return):
            continue
        value = part.value
        desc = ""
        if value is None:
            desc = "None"
        elif isinstance(value, (ast.Name,ast.Attribute)):
            desc = ast.unparse(value)
        elif isinstance(value, ast.Tuple):
            desc = "(" + ", ".join(ast.unparse(x) if isinstance(x,(ast.Name,ast.Attribute)) else "…" for x in value.elts) + ")"
        elif isinstance(value, ast.Dict):
            keys = [str(k.value) for k in value.keys if isinstance(k,ast.Constant) and isinstance(k.value,str)]
            desc = "dict" + (" · " + ", ".join(keys[:6]) + (" …" if len(keys)>6 else "") if keys else "")
        elif isinstance(value, ast.Constant):
            desc = "None" if value.value is None else type(value.value).__name__
        elif isinstance(value, (ast.List,ast.ListComp)):
            desc = "list"
        elif isinstance(value, (ast.Compare,ast.BoolOp)):
            desc = "bool" if isinstance(value,ast.Compare) else "…"
        else:
            desc = "…"
        if desc not in out:
            out.append(desc)
    if not out:
        return "None"
    if "…" in out:
        return ""
    return " / ".join(out[:4]) if len(out)<=4 else ""


def return_expressions(node):
    values = []
    for child in own_nodes(node):
        if isinstance(child, ast.Return) and child.value is not None:
            expr = ast.unparse(child.value)
            if len(expr)>165:
                expr=expr[:162]+"…"
            if expr not in values:
                values.append(expr)
    return values[:4]


def make_record(node, parents, module, path):
    cls = parents and isinstance(parents[-1],ast.ClassDef)
    inner = any(isinstance(p,FUNC) for p in parents)
    qual = ".".join([p.name for p in parents]+[node.name])
    decorators = [ast.unparse(d) for d in node.decorator_list]
    kind = "method" if cls else "function"
    if cls:
        if "classmethod" in decorators: kind="class"
        if "staticmethod" in decorators: kind="static"
        if node.name=="__init__": kind="constructor"
        if "property" in decorators or "cached_property" in decorators: kind="property"
        if any(d.endswith(".setter") for d in decorators): kind="setter"
        if any(d.endswith(".deleter") for d in decorators): kind="deleter"
    if inner:
        kind="nested"
    params=parameters(node.args)
    call_params=params[1:] if cls and kind!="static" and params and params[0][0] in ("self","cls") else params
    required=[k+"="+k if mode=="kw" else k for k,_,default,mode in call_params if default is None and mode!="many"]
    target=qual
    prefix="from "+module+" import "+qual.split(".")[0]+"\n\n"
    if cls and kind in ("method","property","setter","deleter"):
        target="obj."+node.name
        prefix=""
    if kind=="constructor":
        target=qual.rsplit(".",1)[0]
    if kind=="setter":
        call=target+" = "+(required[0] if required else "value")
    elif kind=="deleter":
        call="del "+target
    elif kind=="property":
        call=target
    else:
        call=target+"("+", ".join(required)+")"
    if isinstance(node,ast.AsyncFunctionDef):
        call="await "+call
    if inner:
        call=""
    else:
        call=prefix+call
    key=module.removeprefix("pingu.")+"."+qual
    if kind in ("setter","deleter"):
        key+="."+kind
    return key,dict(module=module,file=path,line=node.lineno,end=node.end_lineno,name=qual,kind=kind,
        home=home(module,qual),signature=qual+"("+ast.unparse(node.args)+")"+(" -> "+ast.unparse(node.returns) if node.returns else ""),
        params=params,code=call,result=summary(node),private=any(n.startswith("_") and not n.endswith("__") for n in qual.split(".")),
        owner=next((p.lineno for p in reversed(parents) if isinstance(p,FUNC)),None))


def relation_index(trees, items, index):
    """Resolve explicit in-package calls. Do not infer calls by suffix alone."""
    from collections import defaultdict
    from importlib.util import resolve_name

    names = defaultdict(list)
    modules, classes, nodes, functions, bindings = {}, set(), {}, {}, {}

    def parts(expr):
        if isinstance(expr, ast.Name):
            return expr.id
        if isinstance(expr, ast.Attribute):
            base = parts(expr.value)
            return base + "." + expr.attr if base else ""
        return ""

    def imports(node, package):
        result = {}
        for child in own_nodes(node):
            if isinstance(child, ast.Import):
                for a in child.names:
                    name = a.name.split(".")[0]
                    result[a.asname or name] = a.name if a.asname else name
            elif isinstance(child, ast.ImportFrom):
                base = resolve_name("." * child.level + (child.module or ""), package)
                for a in child.names:
                    if a.name != "*":
                        result[a.asname or a.name] = base + "." + a.name
        return result

    def walk(obj, mod, package, parents):
        for child in ast.iter_child_nodes(obj):
            if isinstance(child, FUNC):
                uid = index[mod, child.lineno]
                full = mod + "." + items[uid]["name"]
                if items[uid]["kind"] not in {"setter", "deleter"}:
                    names[full].append(uid)
                nodes[uid] = child
                functions[uid] = parents
                bindings[uid] = imports(child, package)
            elif isinstance(child, ast.ClassDef):
                classes.add(".".join([mod]+[p.name for p in parents]+[child.name]))
            walk(child, mod, package, parents+[child] if isinstance(child, SCOPE) else parents)

    for mod, (tree, package) in trees.items():
        modules[mod] = imports(tree, package)
        walk(tree, mod, package, [])

    def canonical(full):
        # Re-exports such as pingu.algorithms -> centerline.graph.
        seen = set()
        while full and full not in seen:
            seen.add(full)
            if full in names or full in classes:
                return full
            option = full.split(".")
            for j in range(len(option)-1, 0, -1):
                home = ".".join(option[:j])
                src = modules.get(home, {}).get(option[j])
                if src:
                    full = ".".join([src]+option[j+1:])
                    break
            else:
                return full
        return full

    def function_id(full):
        full = canonical(full)
        if full in classes:
            full += ".__init__"
        ids = names.get(full, [])
        return ids[0] if len(ids)==1 else None

    def qualified(mod, parents, name):
        return ".".join([mod]+[a.name for a in parents]+[name])

    def add(uid, dest, line, kind="call"):
        if not dest or uid==dest:
            return
        refs = items[uid].setdefault("edges", [])
        if not any(r[0]==dest and r[2]==kind for r in refs):
            refs.append([dest, line, kind])

    for uid, node in nodes.items():
        rec = items[uid]
        mod = rec["module"]
        parents = functions[uid]
        cls = next((a for a in reversed(parents) if isinstance(a,ast.ClassDef)), None)
        owner = qualified(mod, parents[:parents.index(cls)], cls.name) if cls else ""
        scopes = [a for a in parents if isinstance(a,FUNC)]+[node]
        env = dict(modules[mod])
        local = {}
        for fn in scopes:
            token = index[mod,fn.lineno]
            env.update(bindings[token])
            local[fn] = {a.arg for a in [*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs]}
            if fn.args.vararg: local[fn].add(fn.args.vararg.arg)
            if fn.args.kwarg: local[fn].add(fn.args.kwarg.arg)
            local[fn].update(n.id for n in own_nodes(fn) if isinstance(n, ast.Name) and isinstance(n.ctx,ast.Store))
        instances={}
        def resolve(expr):
            raw = parts(expr)
            if not raw:
                if isinstance(expr,ast.Attribute) and isinstance(expr.value,ast.Call):
                    factory = canonical(resolve(expr.value.func))
                    if factory in classes:
                        return factory+"."+expr.attr
                return ""
            first, dot, rest = raw.partition(".")
            if first in {"self","cls"} and owner:
                return owner+dot+rest
            if first in instances and dot:
                return instances[first]+"."+rest
            for scope in reversed(scopes):
                scopeid=index[mod,scope.lineno]
                fqn = mod+"."+items[scopeid]["name"]+"."+raw
                if fqn in names or fqn in classes:
                    return fqn
                if first in bindings[scopeid]:
                    return bindings[scopeid][first]+dot+rest
                if first in local[scope]:
                    return ""
            if first in env:
                return env[first]+dot+rest
            return mod+"."+raw

        # Keep local instance inference conservative: one constructor assignment.
        stores = {}
        for v in own_nodes(node):
            if isinstance(v, ast.Assign) and len(v.targets)==1 and isinstance(v.targets[0],ast.Name):
                key=v.targets[0].id
                if isinstance(v.value,ast.Call):
                    fqn=canonical(resolve(v.value.func))
                    if fqn in classes and key not in stores:
                        instances[key]=fqn
                    else:
                        instances.pop(key,None)
                else:
                    instances.pop(key,None)
                stores[key]=v.lineno

        # Defaults and decorators run when Python defines the function.
        body = ast.Module(body=node.body, type_ignores=[])
        direct = sorted((n for n in own_nodes(body) if isinstance(n,ast.Call)),
                        key=lambda n:(n.lineno,n.col_offset))
        for expr in direct:
            target=function_id(resolve(expr.func))
            add(uid, target, expr.lineno)
            if target:
                # Resolve a function passed to a named callback slot only when
                # its receiving function actually invokes that argument.
                callee = nodes[target]
                slots = [a.arg for a in callee.args.posonlyargs+callee.args.args]
                if items[target]["kind"] in {"method","class","constructor"}:
                    slots=slots[1:]
                supplied=dict(zip(slots,expr.args))
                supplied.update({kw.arg:kw.value for kw in expr.keywords if kw.arg})
                for formal,callable_arg in supplied.items():
                    if not isinstance(callable_arg,(ast.Name,ast.Attribute)):
                        continue
                    callback=function_id(resolve(callable_arg))
                    if not callback or callback==target:
                        continue
                    use=next((n for n in own_nodes(callee) if isinstance(n,ast.Call)
                              and isinstance(n.func,ast.Name) and n.func.id==formal),None)
                    if use:add(target,callback,use.lineno,"callback")
            if uid=="core.workflow.run_steps" and parts(expr.func)=="engine.run_step":
                add(uid,function_id("pingu.core.pipeline.PipelineEngine.run_step"),expr.lineno,"engine")

        # run_step uses a StepId-to-method dictionary. A branch is a possible
        # target, never a statement that every step runs for every request.
        if uid=="core.pipeline.PipelineEngine.run_step":
            dispatch=next(s.value for s in node.body if isinstance(s,ast.Assign)
                          and any(parts(t)=="dispatch" for t in s.targets))
            for step,value in zip(dispatch.keys,dispatch.values):
                for part in ast.walk(value):
                    if isinstance(part,ast.Attribute) and parts(part).startswith("self."):
                        add(uid,function_id(resolve(part)),part.lineno,parts(step))

    for uid,rec in items.items():
        if "edges" in rec:
            rec["edges"].sort(key=lambda item:item[1])
            for dest,line,kind in rec["edges"]:
                items[dest].setdefault("callers",[]).append([uid,line,kind])


def collect(root, calls):
    items, index, sites, trees = {}, {}, {}, {}
    def scan(scope, parents):
        for node in ast.iter_child_nodes(scope):
            if isinstance(node,FUNC):
                key,record=make_record(node,parents,module,rel)
                if key in items:
                    key+="~"+str(node.lineno)
                assert key not in items
                if not record["result"] or "…" in record["result"]:
                    lines=return_expressions(node)
                    if lines:
                        record["expr"]=lines
                # Only report explicit writes to a receiver or workspace in this scope.
                paths=[]
                for expr in own_nodes(ast.Module(body=node.body,type_ignores=[])):
                    if isinstance(expr,ast.Attribute) and isinstance(expr.ctx,ast.Store):
                        path=ast.unparse(expr)
                        if path.startswith(("ws.","workspace.","self.")) and "(" not in path and path not in paths:
                            paths.append(path)
                if paths:
                    record["writes"]=paths[:3]
                items[key]=record
                index[module,node.lineno]=key
                sites.setdefault((module,record["name"]),[]).append(key)
            scan(node,parents+[node] if isinstance(node,SCOPE) else parents)
    functions=0
    for path in sorted((root/"pingu").rglob("*.py")):
        rel=path.relative_to(root).as_posix()
        module=rel[:-3].replace("/",".").removesuffix(".__init__")
        tree=ast.parse(path.read_bytes(),filename=rel)
        functions+=sum(isinstance(node,FUNC) for node in ast.walk(tree))
        trees[module]=(tree, module if path.name=="__init__.py" else module.rpartition(".")[0])
        scan(tree,[])
    assert functions==len(items)
    for key,r in items.items():
        if r["owner"]:
            r["owner"]=index[r["module"],r["owner"]]
            r["home"]=items[r["owner"]]["home"]
    relation_index(trees, items, index)
    existing={}
    for n,f in calls["functions"].items():
        if n=="PINGUConfig":continue
        mod=f["module"]
        if mod=="pingu":mod="pingu.ui.launcher" if n=="launch_gui" else "pingu.api"
        keys=sites.get((mod,n),[])
        if len(keys)!=1:
            raise ValueError(f"Resolve the example for {mod}.{n}: {keys}")
        items[keys[0]]["example"]=n
        existing[n]=keys[0]
    return {"items":items,"aliases":existing}
