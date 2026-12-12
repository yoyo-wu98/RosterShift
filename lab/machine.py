"""Small AST interpreter. Only strings, maps, bounded loops and named inputs. No eval or Python execution."""
import ast

class InvalidRule(Exception):
    pass

class Machine:
    def __init__(self,code):
        self.body=ast.parse(code).body
        if len(list(ast.walk(ast.Module(body=self.body,type_ignores=[]))))>180:
            raise InvalidRule()
    def apply(self,initial,changes,want,reverse):
        self.env=dict(initial=dict(initial),changes=list(changes),want=want,reverse=reverse)
        self.steps=0
        self.block(self.body)
        result=self.env.get('result')
        if type(result)!=str:raise InvalidRule()
        return result
    def val(self,n):
        if isinstance(n,ast.Name):return self.env[n.id]
        if isinstance(n,ast.Constant) and type(n.value) in (str,int,bool,type(None)):return n.value
        if isinstance(n,ast.Subscript):return self.val(n.value)[self.val(n.slice)]
        if isinstance(n,ast.Dict) and not n.keys:return {}
        if isinstance(n,(ast.List,ast.Tuple)):return tuple(self.val(v) for v in n.elts)
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.Not):return not self.val(n.operand)
        if isinstance(n,ast.Compare) and len(n.ops)==1:
            a=self.val(n.left);b=self.val(n.comparators[0])
            if isinstance(n.ops[0],ast.Eq):return a==b
            if isinstance(n.ops[0],ast.NotEq):return a!=b
        if isinstance(n,ast.Call) and not n.keywords:
            if isinstance(n.func,ast.Attribute) and not n.args:
                value=self.val(n.func.value)
                if type(value)==dict and n.func.attr=='items':return tuple(value.items())
                if type(value)==dict and n.func.attr=='copy':return dict(value)
            if isinstance(n.func,ast.Name) and len(n.args)==1:
                arg=self.val(n.args[0])
                if n.func.id=='dict' and type(arg)==dict:return dict(arg)
                if n.func.id=='reversed' and isinstance(arg,(list,tuple)):return tuple(reversed(arg))
        if isinstance(n,ast.IfExp):return self.val(n.body if self.val(n.test) else n.orelse)
        raise InvalidRule()
    def put(self,n,x):
        if isinstance(n,ast.Name):self.env[n.id]=x;return
        if isinstance(n,ast.Subscript) and type(x)==str:
            d=self.val(n.value);k=self.val(n.slice)
            if type(d)==dict and type(k)==str:d[k]=x;return
        if isinstance(n,(ast.Tuple,ast.List)) and len(n.elts)==len(x):
            for field,value in zip(n.elts,x):self.put(field,value)
            return
        raise InvalidRule()
    def block(self,statements):
        for n in statements:
            self.steps+=1
            if self.steps>512:raise InvalidRule()
            if isinstance(n,ast.Assign) and len(n.targets)==1:
                self.put(n.targets[0],self.val(n.value))
            elif isinstance(n,ast.If):
                self.block(n.body if self.val(n.test) else n.orelse)
            elif isinstance(n,ast.For) and not n.orelse:
                seq=self.val(n.iter)
                if not isinstance(seq,(dict,list,tuple)) or len(seq)>32:raise InvalidRule()
                for x in seq:
                    self.put(n.target,x)
                    if self.block(n.body):break
            elif isinstance(n,ast.Break):return True
            else:raise InvalidRule()

def execute(code,state):
    try:return Machine(code).apply(**state)
    except (InvalidRule,ValueError,KeyError,TypeError,IndexError,RecursionError,SyntaxError,RuntimeError,OverflowError):
        return None
