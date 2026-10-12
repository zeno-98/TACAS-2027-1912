from Model.CircomSourceCode.CircomBuildinWords import CBW
from Tools.Check import require_type


class Function:
    __function_dic = None

    @staticmethod
    def parse_definitions(definitions):
        return {
            value.get_name(): value
            for item in definitions
            if CBW.Function.value in item
            for value in [Function(item[CBW.Function.value])]
        }

    @staticmethod
    def init_definitions(definitions):
        """Legacy registry API; new callers use VerificationContext."""
        Function.__function_dic = Function.parse_definitions(definitions)

    @staticmethod
    def get_function(name):
        require_type(str, name)
        return Function.__function_dic[name]

    get_Function = get_function

    def __init__(self, js_function):
        self.__name = js_function[CBW.name.value]
        self.__body = js_function[CBW.body.value]
        self.__args = js_function[CBW.args.value]
        self.__called_times = 0

    def prepare_call_function(self):
        suffix = f"[{self.__called_times}]"
        self.__called_times += 1
        return suffix

    def get_called_times(self):
        return self.__called_times

    def get_name(self):
        return self.__name

    def get_body(self):
        return self.__body

    def get_block(self):
        return self.__body[CBW.Block.value]


    def get_args(self):
        return self.__args
