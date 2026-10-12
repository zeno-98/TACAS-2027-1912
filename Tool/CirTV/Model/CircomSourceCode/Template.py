from Model.CircomSourceCode.CircomBuildinWords import CBW
from Tools.Check import require_type


class Template:

    __template_dic = None

    @staticmethod
    def parse_definitions(definitions):
        return {
            value.get_name(): value
            for item in definitions
            if CBW.Template.value in item
            for value in [Template(item[CBW.Template.value])]
        }

    @staticmethod
    def init_definitions(definitions):
        """Legacy registry API; new callers use VerificationContext."""
        Template.__template_dic = Template.parse_definitions(definitions)

    @staticmethod
    def get_template(name):
        require_type(str, name)
        return Template.__template_dic[name]

    get_Template = get_template

    def __init__(self, js_template):
        self.__name = js_template[CBW.name.value]
        self.__body = js_template[CBW.body.value]
        self.__args = js_template[CBW.args.value]
        self.__component_num = 0

    def get_name(self):
        return self.__name

    def get_body(self):
        return self.__body

    def prepare_build_component(self):
        suffix = f"[{self.__component_num}]"
        self.__component_num += 1
        return suffix

    def get_component_num(self):
        return self.__component_num

    def get_block(self):
        return self.__body[CBW.Block.value]


    def get_args(self):
        return self.__args
