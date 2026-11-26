"""Safe, typed model-contract failures; exception messages contain no content."""


class ModelOutputError(ValueError):
    CODES = {'invalid_model_output', 'invalid_json', 'incomplete_output', 'coverage_mismatch',
             'invalid_decision', 'invalid_excerpt'}

    def __init__(self, message, *, code='invalid_model_output'):
        super().__init__(message)
        self.code = code if code in self.CODES else 'invalid_model_output'
